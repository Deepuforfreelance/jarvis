/* Runs first: how large everything is drawn, kept on this device. It uses the phone's own page scaling. */
window.PHONE_SIZE = (() => {
  const touch = () => matchMedia('(pointer:coarse)').matches, size = () => { let n = 100; try { n = +localStorage.getItem('phone-size') || 100; } catch {} return Math.min(115, Math.max(80, n)); };
  const fit = () => { if (!touch()) return; const n = size() / 100, w = Math.min(screen.width, screen.height); document.querySelector('meta[name=viewport]').content = n === 1 ? 'width=device-width, initial-scale=1, viewport-fit=cover' : `width=${Math.round(w / n)}, initial-scale=${n}, minimum-scale=${n}, viewport-fit=cover`; document.documentElement.style.setProperty('--sc', Math.min(1, n)); };
  fit(); return { touch, size, fit };
})();
