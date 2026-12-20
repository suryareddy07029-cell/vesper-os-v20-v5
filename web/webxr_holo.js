/**
 * VESPER OS v5 — WebXR Spatial Hologram Launcher (Android XR / Meta Quest / VisionOS).
 */
window.VesperWebXR = {
  async enterAR(statusEl) {
    if (!navigator.xr) {
      statusEl.textContent = '🥽 WebXR requires an AR/VR headset or Android XR browser. Using 3D Hologram Canvas.';
      return;
    }
    const supported = await navigator.xr.isSessionSupported('immersive-ar').catch(() => false);
    if (!supported) {
      statusEl.textContent = '🥽 Immersive AR not detected on this device. 3D Hologram Canvas + Air Gestures active.';
      return;
    }
    const session = await navigator.xr.requestSession('immersive-ar');
    statusEl.textContent = '🥽 Spatial AR Hologram Session Active!';
    session.addEventListener('end', () => { statusEl.textContent = '🏛️ Returned to 3D Architect Studio'; });
  }
};
