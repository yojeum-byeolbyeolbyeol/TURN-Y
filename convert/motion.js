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

  // ---- 종류별 장면 3장 ----
  const KINDS = ['동물', '식물', '기타'];
  const ORDER = [0, 1, 2, 1]; // 장면 1→2→3→2→1… 왕복
  const DEG = Math.PI / 180;

  // sx·sy: 가로·세로 크기, angle: 기울기(도), lift: 위로 띄우기(그림 높이 대비, 음수면 아래로)
  // shift: 옆으로 옮기기(그림 폭 대비, 음수면 왼쪽), pivot: 'center' = 가운데, 'bottom' = 아래쪽 가운데
  const MOVES = {
    동물: { pivot: 'bottom', frames: [{ shift: -0.15 }, {}, { shift: 0.15 }] },                               // 좌우로 이동
    식물: { pivot: 'bottom', frames: [{ sx: 0.9, sy: 0.9, lift: -0.03 }, {}, { sx: 1.1, sy: 1.1, lift: 0.03 }] }, // 커졌다 작아졌다
    기타: { pivot: 'bottom', frames: [{ angle: -8 }, { angle: 0 }, { angle: 8 }] },                           // 좌우로 기울기
  };

  // 원본 1장으로 장면 3장(캔버스)을 만든다. 3장은 모두 같은 크기라서 바꿔 보여도 흔들리지 않는다.
  // maxSide: 화면용으로 줄일 최대 크기(픽셀)
  function makeFrames(src, kind, maxSide = Infinity) {
    const move = MOVES[kind] || MOVES.기타;
    const k = Math.min(1, maxSide / Math.max(src.width, src.height));
    const w = src.width * k;
    const h = src.height * k;
    const px = w / 2;
    const py = move.pivot === 'center' ? h / 2 : h;
    const steps = move.frames.map((f) => ({
      sx: f.sx ?? 1,
      sy: f.sy ?? 1,
      a: (f.angle ?? 0) * DEG,
      dx: (f.shift ?? 0) * w,
      dy: -(f.lift ?? 0) * h,
    }));

    // 3장이 모두 들어가는 판 크기 구하기 (기울이거나 커져도 잘리지 않게)
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    const corners = [[-px, -py], [w - px, -py], [-px, h - py], [w - px, h - py]];
    for (const s of steps) {
      const cos = Math.cos(s.a), sin = Math.sin(s.a);
      for (const [x, y] of corners) {
        const X = cos * s.sx * x - sin * s.sy * y + s.dx;
        const Y = sin * s.sx * x + cos * s.sy * y + s.dy;
        minX = Math.min(minX, X); maxX = Math.max(maxX, X);
        minY = Math.min(minY, Y); maxY = Math.max(maxY, Y);
      }
    }

    return steps.map((s) => {
      const c = document.createElement('canvas');
      c.width = Math.ceil(maxX - minX);
      c.height = Math.ceil(maxY - minY);
      const ctx = c.getContext('2d');
      ctx.translate(-minX + s.dx, -minY + s.dy);
      ctx.rotate(s.a);
      ctx.scale(s.sx, s.sy);
      ctx.drawImage(src, -px, -py, w, h);
      return c;
    });
  }

  return { findDrawingBox, cropToDrawing, KINDS, ORDER, makeFrames };
})();
