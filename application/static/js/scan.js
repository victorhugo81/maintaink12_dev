// Read a QR label with the camera (scan_start.html). Only some browsers can do
// this themselves (Chrome on Android); elsewhere the page keeps its advice to
// use the phone's own camera app, which opens the same address.
(function () {
  var video = document.getElementById('scan-video'), start = document.getElementById('scan-start');
  var stop = document.getElementById('scan-stop'), status = document.getElementById('scan-status');
  if (!('BarcodeDetector' in window) || !navigator.mediaDevices) { return; }  // no camera over plain http either
  var LABEL = /\/(scan\/(room|facility|asset)|edit_asset)\/\d+$/;  // edit_asset: labels printed before the scan page
  var stream = null, timer = null, detector = null, starting = false;

  // Only the path is used, so a code can never lead to another website
  function labelPath(text) {
    try { var match = LABEL.exec(new URL(text).pathname); return match && match[0]; } catch (e) { return null; }
  }
  function end(message) {
    clearTimeout(timer);
    if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; }
    video.srcObject = null; video.hidden = stop.hidden = true; start.hidden = false;
    if (message) { status.textContent = message; }
  }
  function look() {
    if (!stream) { return; }
    detector.detect(video).then(function (codes) {
      if (!stream) { return; }
      var path = codes.map(function (c) { return labelPath(c.rawValue); }).filter(Boolean)[0];
      if (path) { end('Label found. Opening it.'); window.location.href = path; return; }
      if (codes.length) { status.textContent = 'This code is not one of our labels.'; }
      timer = setTimeout(look, 250);
    }).catch(function () { timer = setTimeout(look, 500); });
  }
  BarcodeDetector.getSupportedFormats().then(function (formats) {
    if (formats.indexOf('qr_code') === -1) { return; }
    detector = new BarcodeDetector({ formats: ['qr_code'] });
    status.textContent = 'Your browser will ask to use the camera. The picture stays on your phone.';
    start.hidden = false;
  }).catch(function () { /* keep the advice */ });
  start.addEventListener('click', function () {
    if (starting) { return; }
    starting = true;
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } }).then(function (s) {
      stream = s; video.srcObject = s; video.hidden = stop.hidden = false; start.hidden = true;
      status.textContent = 'Point the camera at a label.';
      stop.focus();
      return video.play().then(look);
    }).catch(function (e) {
      end(e.name === 'NotAllowedError' ? 'The camera is blocked. Allow it in your browser settings, or use your phone\'s camera app.'
        : 'The camera could not be started. Use your phone\'s camera app, or type the number below.');
    }).then(function () { starting = false; });
  });
  stop.addEventListener('click', function () { end('Camera stopped.'); start.focus(); });
  window.addEventListener('pagehide', function () { end(); });
  document.addEventListener('visibilitychange', function () { if (document.hidden && stream) { end('Camera stopped.'); } });
})();
