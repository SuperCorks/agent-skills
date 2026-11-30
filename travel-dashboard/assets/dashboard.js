const offlineStatus = document.querySelector("#offline-status");

if (window.isSecureContext && "serviceWorker" in navigator && location.protocol !== "file:") {
  const workers = navigator.serviceWorker;
  const revision = document.body.dataset.revision;
  const checkRevision = () => workers.controller?.postMessage("offline-revision");

  offlineStatus.hidden = false;
  offlineStatus.textContent = "Preparing offline copy…";
  const timeout = window.setTimeout(() => {
    offlineStatus.textContent = "Offline copy is still unavailable.";
  }, 15000);
  workers.addEventListener("message", (event) => {
    if (event.source === workers.controller && event.data?.revision === revision) {
      window.clearTimeout(timeout);
      offlineStatus.textContent = "Ready offline";
    }
  });
  workers.addEventListener("controllerchange", checkRevision);
  checkRevision();
  workers.register("./sw.js", { updateViaCache: "none" }).then(checkRevision).catch(() => {
    if (!workers.controller) {
      window.clearTimeout(timeout);
      offlineStatus.textContent = "Offline copy could not be prepared.";
    }
  });
}

const installButton = document.querySelector("#install-app");
const installStatus = document.querySelector("#install-status");
const nativeInstall = window.isSecureContext && typeof navigator.install === "function";
let deferredPrompt;

if (nativeInstall && !matchMedia("(display-mode: standalone)").matches) {
  installButton.hidden = false;
}
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  deferredPrompt = event;
  installButton.hidden = false;
});
window.addEventListener("appinstalled", () => {
  deferredPrompt = undefined;
  installButton.hidden = true;
});
installButton.addEventListener("click", async () => {
  if (installButton.getAttribute("aria-disabled") === "true") return;
  const prompt = deferredPrompt;
  deferredPrompt = undefined;
  installButton.setAttribute("aria-disabled", "true");
  try {
    if (nativeInstall) {
      await navigator.install();
      installStatus.textContent = "Dashboard installed or opened.";
      installButton.hidden = true;
    } else if (prompt) {
      await prompt.prompt();
      const { outcome } = await prompt.userChoice;
      installStatus.textContent = outcome === "accepted" ? "Dashboard installed." : "Installation canceled.";
      installButton.hidden = !deferredPrompt;
    }
  } catch (error) {
    installStatus.textContent = error.name === "AbortError" ? "Installation canceled." : "Installation could not start.";
    installButton.hidden = !nativeInstall && !deferredPrompt;
  } finally {
    installButton.removeAttribute("aria-disabled");
  }
});
