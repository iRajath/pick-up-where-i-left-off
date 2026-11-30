"use strict";

const $ = (id) => document.getElementById(id);
const prompts = {
  capture: "Say where you stopped and what to try next. Include the project name if you haven’t selected it.",
  recall: "Ask where you left off and include the project name.",
  next: "What should you try first when you return?",
};
const controls = ["capture", "recall", "sample", "speak-next", "discard", "project-choice"];
let projects = [];
let draft;
let current;
let busy = false;
const readback = new Audio();

function showView(view) {
  for (const id of ["idle", "recording", "review"]) {
    $(id).hidden = id !== view;
  }
}

function feedback(message = "", isError = false) {
  const node = $("feedback");
  node.textContent = message;
  node.hidden = !message;
  node.classList.toggle("error", isError);
}

function setBusy(value) {
  busy = value;
  for (const id of controls) $(id).disabled = value;
  $("review").querySelector('[type="submit"]').disabled = value;
}

async function api(path, body) {
  const response = await fetch(path, body ? { method: "POST", body } : {});
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || "The app couldn’t finish that. Try again.");
  return result;
}

function refreshProjectList() {
  const selection = $("project-choice").value;
  const list = $("projects");
  const picker = $("project-choice");
  list.replaceChildren();
  picker.length = 1;
  $("empty").hidden = projects.length > 0;
  $("project-count").textContent = projects.length;

  for (const handoff of projects) {
    picker.add(new Option(handoff.project, handoff.project));
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = handoff.project;
    button.addEventListener("click", () => {
      feedback();
      showHandoff(handoff, false);
    });
    item.append(button);
    list.append(item);
  }
  if (projects.some((handoff) => handoff.project === selection)) picker.value = selection;
}

function readWithBrowser(handoff) {
  if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
    feedback("Readback isn’t available in this browser. The next step and original audio are still available.");
    return;
  }
  speechSynthesis.cancel();
  const message = new SpeechSynthesisUtterance(handoff.next_action);
  message.lang = /[\u0900-\u097f]/u.test(handoff.next_action) ? "hi-IN" : "en-IN";
  const voices = speechSynthesis.getVoices();
  const language = message.lang.split("-")[0];
  const local = voices.filter((voice) => voice.localService);
  message.voice = local.find((voice) => voice.lang === message.lang)
    || local.find((voice) => voice.lang.startsWith(language))
    || null;
  message.addEventListener("error", (event) => {
    if (!["interrupted", "canceled"].includes(event.error)) {
      feedback("Couldn’t read this aloud. Try the readback button or play the original recording.");
    }
  });
  speechSynthesis.speak(message);
}

function readAloud(handoff) {
  window.speechSynthesis?.cancel();
  $("playback").pause();
  readback.src = `/api/handoffs/${handoff.id}/next-audio`;
  readback.play().catch((error) => {
    if (error.name === "NotAllowedError") {
      feedback("Select Read next step aloud to play the answer.");
    } else if (error.name !== "AbortError" && current?.id === handoff.id) {
      readWithBrowser(handoff);
    }
  });
}

function showHandoff(handoff, speak) {
  readback.pause();
  window.speechSynthesis?.cancel();
  current = handoff;
  $("result-project").textContent = handoff.project;
  $("result-status").textContent = handoff.status;
  $("result-status").hidden = !handoff.status;
  $("result-action").textContent = handoff.next_action;
  $("playback").src = `/api/handoffs/${handoff.id}/audio?v=${encodeURIComponent(handoff.updated_at)}`;
  $("result").hidden = false;
  $("result-project").focus();
  if (speak) readAloud(handoff);
}

function formWithAudio(source) {
  const form = new FormData();
  if (source === "attendance") {
    form.set("sample", source);
  } else {
    form.set("audio", source, "recording");
  }
  return form;
}

async function analyze(mode, source) {
  setBusy(true);
  feedback("Listening back to your recording…");
  const returnView = mode === "next" ? "review" : "idle";
  showView(returnView);
  if (mode === "recall") {
    $("result").hidden = true;
    $("recall-transcript").hidden = true;
  }

  try {
    const form = formWithAudio(source);
    form.set("mode", mode);
    if (mode === "capture") form.set("project", $("project-choice").value);
    const result = await api("/api/transcribe", form);
    feedback();

    if (mode === "capture") {
      draft = { transcript: result.transcript, audio: source };
      $("transcript").textContent = result.transcript;
      $("project").value = result.project;
      $("status").value = result.status;
      $("next-action").value = result.next_action;
      showView("review");
      if (!result.next_action) feedback(prompts.next);
      ($(result.project ? "next-action" : "project")).focus();
    } else if (mode === "next") {
      $("next-action").value = result.next_action;
      $("next-action").focus();
    } else {
      $("recall-transcript").textContent = `Heard “${result.transcript}”`;
      $("recall-transcript").hidden = false;
      if (result.handoff) showHandoff(result.handoff, true);
      else feedback(projects.length ? "Which project do you want to resume? Choose one from the list." : "Save a handoff first, then ask where you left off.");
    }
  } catch (error) {
    feedback(error.message, true);
  } finally {
    setBusy(false);
  }
}

async function startRecording(mode) {
  if (busy) return;
  feedback();
  const previousView = mode === "next" ? "review" : "idle";

  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    feedback("Recording needs microphone access on localhost or HTTPS. You can try the sample from the workspace.", true);
    return;
  }

  setBusy(true);
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mimeType = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"]
      .find((type) => MediaRecorder.isTypeSupported(type));
    const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
    const chunks = [];
    let canceled = false;
    let timer;
    const startedAt = Date.now();

    function cleanup() {
      clearInterval(timer);
      stream.getTracks().forEach((track) => track.stop());
      $("stop").onclick = null;
      $("cancel-recording").onclick = null;
    }

    recorder.addEventListener("dataavailable", (event) => {
      if (event.data.size) chunks.push(event.data);
    });
    recorder.addEventListener("error", () => {
      canceled = true;
      cleanup();
      showView(previousView);
      setBusy(false);
      feedback("Recording stopped unexpectedly. Try again.", true);
    });
    recorder.addEventListener("stop", () => {
      cleanup();
      if (canceled) {
        showView(previousView);
        setBusy(false);
        return;
      }
      analyze(mode, new Blob(chunks, { type: recorder.mimeType }));
    });
    $("stop").onclick = () => {
      if (recorder.state === "recording") recorder.stop();
    };
    $("cancel-recording").onclick = () => {
      canceled = true;
      if (recorder.state === "recording") recorder.stop();
    };

    window.speechSynthesis?.cancel();
    readback.pause();
    $("playback").pause();
    recorder.start();
    $("record-prompt").textContent = prompts[mode];
    $("timer").textContent = "0:00";
    timer = setInterval(() => {
      const seconds = Math.floor((Date.now() - startedAt) / 1000);
      $("timer").textContent = `0:${String(seconds).padStart(2, "0")}`;
      if (seconds >= 40 && recorder.state === "recording") recorder.stop();
    }, 250);
    showView("recording");
    $("stop").focus();
  } catch (error) {
    stream?.getTracks().forEach((track) => track.stop());
    setBusy(false);
    feedback("Microphone unavailable. Allow it in your browser’s site settings, or try the sample recording from the workspace.", true);
  }
}

$("capture").addEventListener("click", () => startRecording("capture"));
$("recall").addEventListener("click", () => startRecording("recall"));
$("speak-next").addEventListener("click", () => startRecording("next"));
$("sample").addEventListener("click", () => analyze("capture", "attendance"));
$("read").addEventListener("click", () => { if (current) readAloud(current); });
$("playback").addEventListener("play", () => {
  readback.pause();
  window.speechSynthesis?.cancel();
});
$("discard").addEventListener("click", () => {
  draft = undefined;
  feedback();
  showView("idle");
  $("capture").focus();
});

$("review").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!draft || busy) return;
  setBusy(true);
  try {
    const form = formWithAudio(draft.audio);
    for (const [key, value] of new FormData(event.target)) form.set(key, value);
    form.set("transcript", draft.transcript);
    const { handoff } = await api("/api/handoffs", form);
    projects = [handoff, ...projects.filter((project) => project.id !== handoff.id)];
    refreshProjectList();
    $("recall-transcript").hidden = true;
    showView("idle");
    showHandoff(handoff, false);
    feedback("Handoff saved. Ask where you left off when you return.");
    draft = undefined;
  } catch (error) {
    feedback(error.message, true);
  } finally {
    setBusy(false);
  }
});

api("/api/handoffs").then(({ handoffs }) => {
  projects = handoffs;
  refreshProjectList();
}).catch((error) => feedback(error.message, true));
