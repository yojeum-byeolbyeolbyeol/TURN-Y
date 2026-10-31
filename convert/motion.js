// 움직임 미리보기용 함수 모음 — 변환 실험실(lab.html)과 샘플 모아보기(gallery.html)가 같이 쓴다.
// 모두 브라우저 안에서 코드로만 처리한다. 그림을 밖으로 보내지 않는다.
// character.js와 같은 페이지에 불러와도 이름이 겹치지 않게 Motion 안에 모아 둔다.

const Motion = (() => {
  const MARGIN = 16;      // 잘라 낼 때 가장자리에 남길 여유(픽셀)
  const WHITE_LIMIT = 235; // R·G·B가 모두 이보다 밝으면 흰 배경으로 본다

  // 투명하거나 거의 흰색인 곳은 '그림 바깥'으로 본다
  function isOutside(d, i) {
    return d[i + 3] < 128 || (d[i] > WHITE_LIMIT && d[i + 1] > WHITE_LIMIT && d[i + 2] > WHITE_LIMIT);
  }

  // 그림이 있는 범위 { x, y, w, h }. 아무것도 없으면 null
  function findDrawingBox(canvas) {
    const { width, height } = canvas;
    const d = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, width, height).data;
    let minX = width, minY = height, maxX = -1, maxY = -1;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        if (isOutside(d, (y * width + x) * 4)) continue;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
    if (maxX < 0) return null;
    const x = Math.max(0, minX - MARGIN);
    const y = Math.max(0, minY - MARGIN);
    return {
      x,
      y,
      w: Math.min(width, maxX + MARGIN + 1) - x,
      h: Math.min(height, maxY + MARGIN + 1) - y,
    };
  }

  // 그림 부분만 잘라 낸 새 캔버스. 빈 그림이면 null
  function cropToDrawing(canvas) {
    const box = findDrawingBox(canvas);
    if (!box) return null;
    const out = document.createElement('canvas');
    out.width = box.w;
    out.height = box.h;
    out.getContext('2d').drawImage(canvas, box.x, box.y, box.w, box.h, 0, 0, box.w, box.h);
    return out;
  }

  return { findDrawingBox, cropToDrawing };
})();
