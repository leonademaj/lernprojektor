import { connectRecognition, spokenNumber } from "/sprache.mjs";

export function connectAnswerVoice(container, submit) {
  if (window.projektorLokal || !(window.SpeechRecognition ?? window.webkitSpeechRecognition)) {
    return { setReady() {} };
  }

  const controls = document.createElement("div");
  controls.className = "projector-voice";
  controls.innerHTML = `
    <div><button type="button" class="voice-button">Antwort sprechen</button>
    <button type="button" data-automatic-voice></button></div>
    <p class="voice-status" role="status"></p>
    <small>Der Browser kann Ton zur Spracherkennung an seinen Anbieter übertragen.</small>`;
  container.append(controls);

  const button = controls.querySelector(".voice-button");
  let ready = false;
  button.disabled = true;
  const voice = connectRecognition({
    button,
    status: controls.querySelector(".voice-status"),
    note: controls.querySelector("small"),
    automaticButton: controls.querySelector("[data-automatic-voice]"),
    stopPlayback() {},
    isReady: () => ready,
    prompt: () => "Ich höre zu. Sag deine Antwort.",
    handle(transcript) {
      const value = spokenNumber(transcript);
      return ready && value !== null && submit(value);
    },
  });

  return {
    setReady(value) {
      ready = value;
      button.disabled = !value;
      if (value) voice.startAutomatic();
      else voice.reset();
    },
  };
}
