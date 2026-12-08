const video = document.getElementById("camera");
const placeholder = document.getElementById("camera-placeholder");
const startButton = document.getElementById("start-camera");
const captureButton = document.getElementById("capture-camera");
const stopButton = document.getElementById("stop-camera");
const uploadInput = document.getElementById("photo-file");
const uploadButton = document.getElementById("analyze-upload");
const resultBox = document.getElementById("face-result");
const saveCheckbox = document.getElementById("save-face-result");

let cameraStream = null;

function showMessage(message, isError = false) {
  resultBox.textContent = message;
  resultBox.classList.toggle("error-text", isError);
}

async function sendImage(blob) {
  const formData = new FormData();
  formData.append("image", blob, "camera-frame.jpg");
  if (saveCheckbox.checked) formData.append("save_result", "yes");

  showMessage("Analyzing image. The first analysis can take a little while...");
  captureButton.disabled = true;
  uploadButton.disabled = true;

  try {
    const response = await fetch("/analyze-face", {
      method: "POST",
      body: formData,
      headers: {"X-CSRFToken": document.querySelector('meta[name="csrf-token"]')?.content || ""}
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Analysis failed.");

    const scores = Object.entries(data.all_scores || {})
      .sort((a, b) => b[1] - a[1])
      .map(([label, score]) => `${label}: ${score}%`)
      .join(" · ");

    showMessage(`${data.label}\nModel confidence-like score: ${data.score}%\n${scores}\n\nThis is an expression-model estimate, not a confirmed emotion.`);
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    captureButton.disabled = !cameraStream;
    uploadButton.disabled = false;
  }
}

startButton.addEventListener("click", async () => {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user" },
      audio: false
    });
    video.srcObject = cameraStream;
    video.style.display = "block";
    placeholder.style.display = "none";
    startButton.disabled = true;
    captureButton.disabled = false;
    stopButton.disabled = false;
  } catch (error) {
    showMessage("Camera access failed. Allow camera permission and use localhost or HTTPS. " + error.message, true);
  }
});

captureButton.addEventListener("click", () => {
  if (!video.videoWidth || !video.videoHeight) {
    showMessage("Wait until the camera preview is ready.", true);
    return;
  }
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  canvas.toBlob(blob => {
    if (blob) sendImage(blob);
  }, "image/jpeg", 0.88);
});

stopButton.addEventListener("click", () => {
  if (cameraStream) cameraStream.getTracks().forEach(track => track.stop());
  cameraStream = null;
  video.srcObject = null;
  video.style.display = "none";
  placeholder.style.display = "grid";
  startButton.disabled = false;
  captureButton.disabled = true;
  stopButton.disabled = true;
});

uploadButton.addEventListener("click", () => {
  const file = uploadInput.files[0];
  if (!file) {
    showMessage("Choose an image first.", true);
    return;
  }
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
    showMessage("Please upload a JPG, PNG, or WebP image.", true);
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    showMessage("Image must be smaller than 5 MB.", true);
    return;
  }
  sendImage(file);
});

window.addEventListener("beforeunload", () => {
  if (cameraStream) cameraStream.getTracks().forEach(track => track.stop());
});
