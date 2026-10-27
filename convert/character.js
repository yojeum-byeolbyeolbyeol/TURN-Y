// makeCharacter(canvas) — 임시 버전
// A가 화면을 먼저 만들 수 있게 만든 것. B가 같은 이름의 진짜 함수로 바꾼다.
//
// 약속 (CLAUDE.md 'A↔B 약속'):
//   Promise로 { image, colors, kind, ms } 를 돌려준다.
//   image  : PNG Blob (투명 배경)
//   colors : 대표 색 3개, '#rrggbb' 글자. 그림에 쓰인 색이 3개보다 적으면 그만큼만 들어간다
//   kind   : "사람" | "동물" | "사물" | "기타"
//   ms     : 처리 시간(밀리초)
//   실패하면 kind: "기타", 원래 그림을 그대로 image로 쓴다.
//
// 임시 버전이 하는 일: 그림이 있는 부분만 잘라 내기, 많이 쓰인 색 세기. kind는 항상 "기타".

const CROP_MARGIN = 16; // 잘라 낼 때 가장자리에 남길 여유(픽셀)
const COLOR_SAME = 48;  // R·G·B 차이의 합이 이보다 작으면 같은 색으로 본다

async function makeCharacter(canvas) {
  const start = performance.now();
  try {
    const { width, height } = canvas;
    const data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, width, height).data;

    // 그림이 있는 범위 찾기 + 색 세기
    let minX = width, minY = height, maxX = -1, maxY = -1;
    const counts = new Map();
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const i = (y * width + x) * 4;
        if (data[i + 3] < 128) continue; // 거의 투명한 곳은 건너뛴다
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        const key = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2];
        counts.set(key, (counts.get(key) || 0) + 1);
      }
    }
    if (maxX < 0) throw new Error('그림이 비어 있음');

    const sx = Math.max(0, minX - CROP_MARGIN);
    const sy = Math.max(0, minY - CROP_MARGIN);
    const w = Math.min(width, maxX + CROP_MARGIN + 1) - sx;
    const h = Math.min(height, maxY + CROP_MARGIN + 1) - sy;
    const out = document.createElement('canvas');
    out.width = w;
    out.height = h;
    out.getContext('2d').drawImage(canvas, sx, sy, w, h, 0, 0, w, h);

    // 많이 쓰인 색부터 고르되, 선 가장자리에서 생기는 '거의 같은 색'은 건너뛴다
    const picked = [];
    for (const [key] of [...counts.entries()].sort((a, b) => b[1] - a[1])) {
      if (picked.every((p) => colorDistance(p, key) > COLOR_SAME)) picked.push(key);
      if (picked.length === 3) break;
    }
    const colors = picked.map((key) => '#' + key.toString(16).padStart(6, '0'));

    return { image: await toPngBlob(out), colors, kind: '기타', ms: Math.round(performance.now() - start) };
  } catch (err) {
    console.warn('makeCharacter 실패, 원래 그림을 그대로 씀:', err);
    return { image: await toPngBlob(canvas), colors: [], kind: '기타', ms: Math.round(performance.now() - start) };
  }
}

function colorDistance(a, b) {
  return Math.abs((a >> 16) - (b >> 16))
    + Math.abs(((a >> 8) & 255) - ((b >> 8) & 255))
    + Math.abs((a & 255) - (b & 255));
}

function toPngBlob(canvas) {
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
}
