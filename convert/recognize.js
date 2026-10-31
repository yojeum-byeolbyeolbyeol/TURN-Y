// 그림 인식 — ml5.js 1.4.0 DoodleNet으로 그림이 무엇인지 맞히고, 움직임 분류(동물/식물/기타)를 정한다.
// 이 파일보다 먼저 ml5 라이브러리(https://unpkg.com/ml5@1.4.0/dist/ml5.js)를 불러와야 한다.
// 인식은 브라우저 안에서 한다. 인터넷으로는 라이브러리·모델 파일을 받기만 하고 그림은 보내지 않는다.
// 다른 파일과 이름이 겹치지 않게 Recognizer 안에 모아 둔다.

const Recognizer = (() => {
  const MODEL_NAME = 'doodlenet';
  const TOP_K = 5;
  const MIN_SCORE = 0.4;          // 동물·식물 점수 합이 이보다 낮으면 기타
  const LOAD_TIMEOUT_MS = 30000;  // 이 시간이 지나도 준비가 안 되면 오류로 본다
  const INPUT_SIZE = 280;         // 인식용 복사본 크기(정사각형)
  const PAD_RATIO = 0.1;          // 정사각형 가장자리 여유
  const WHITE_LIMIT = 235;        // R·G·B가 모두 이보다 밝으면 흰 배경으로 본다
  // DoodleNet은 그림을 28×28로 줄여서 본다. 복사본(280px)에서 선이 이보다 가늘면 흐려져서
  // 엉뚱한 답(rain, beach…)이 나온다 (10/31 실험: 4·8px → rain, 16px → cat 67%). 그래서 이 굵기로 맞춘다.
  const TARGET_STROKE = 16;

  // DoodleNet 345개 이름 중 동물·식물로 볼 것 (10/31 팀 결정). 나머지는 모두 기타.
  // 곤충·바다생물도 동물. 사람·과일·채소는 기타.
  // animal_migration·rain·camouflage처럼 알아보기 힘든 그림에서 자주 나오는 헛답은 일부러 넣지 않았다.
  const GROUPS = {
    동물: [
      'ant', 'bat', 'bear', 'bee', 'bird', 'butterfly', 'camel', 'cat', 'cow', 'crab',
      'crocodile', 'dog', 'dolphin', 'dragon', 'duck', 'elephant', 'fish', 'flamingo', 'frog', 'giraffe',
      'hedgehog', 'horse', 'kangaroo', 'lion', 'lobster', 'monkey', 'mosquito', 'mouse', 'octopus', 'owl',
      'panda', 'parrot', 'penguin', 'pig', 'rabbit', 'raccoon', 'rhinoceros', 'scorpion', 'sea_turtle', 'shark',
      'sheep', 'snail', 'snake', 'spider', 'squirrel', 'swan', 'teddy-bear', 'tiger', 'whale', 'zebra',
    ],
    식물: ['bush', 'cactus', 'flower', 'garden', 'grass', 'house_plant', 'leaf', 'mushroom', 'palm_tree', 'tree'],
  };
  const GROUP_OF = new Map();
  for (const [group, labels] of Object.entries(GROUPS)) {
    for (const label of labels) GROUP_OF.set(label, group);
  }
  function groupOf(label) {
    return GROUP_OF.get(label) || '기타';
  }

  // ---- 모델 불러오기 (한 번만. 실패하면 다음에 다시 시도할 수 있다) ----
  let classifier = null;
  let loading = null;

  // 오류에는 code를 붙인다: 'no-library' | 'timeout' | 'model'
  function fail(code, message) {
    const err = new Error(message);
    err.code = code;
    return err;
  }

  function blankSheet() {
    const c = document.createElement('canvas');
    c.width = c.height = INPUT_SIZE;
    const x = c.getContext('2d');
    x.fillStyle = '#ffffff';
    x.fillRect(0, 0, INPUT_SIZE, INPUT_SIZE);
    return c;
  }

  async function loadOnce() {
    if (typeof ml5 === 'undefined') throw fail('no-library', 'ml5 라이브러리를 불러오지 못함');
    let timer = 0;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => reject(fail('timeout', '모델 불러오기 시간 초과')), LOAD_TIMEOUT_MS);
    });
    try {
      const c = await Promise.race([ml5.imageClassifier(MODEL_NAME), timeout]);
      // ml5 1.4.0은 모델 파일을 못 받아도 '성공'으로 끝나고, 오류를 model 자리에 넣어 둔다 (10/31 확인).
      // 그래서 (1) model 자리에 오류가 있는지 보고, (2) 빈 흰 종이로 한 번 시험 인식해서 진짜 준비됐는지 확인한다.
      if (c.model instanceof Error) throw fail('model', c.model.message);
      await Promise.race([c.classify(blankSheet(), 1), timeout]);
      classifier = c;
      return c;
    } catch (err) {
      throw err.code ? err : fail('model', String((err && err.message) || err));
    } finally {
      clearTimeout(timer);
    }
  }

  function load() {
    if (!loading) loading = loadOnce().catch((err) => { loading = null; throw err; });
    return loading;
  }

  function isReady() {
    return classifier !== null;
  }

  // ---- 인식용 복사본: 그림 부분만 → 정사각형 → 흰 배경 + 검은 선 (원래 그림은 건드리지 않음) ----
  function isOutside(d, i) {
    return d[i + 3] < 128 || (d[i] > WHITE_LIMIT && d[i + 1] > WHITE_LIMIT && d[i + 2] > WHITE_LIMIT);
  }

  // 그림이 없으면 null
  function makeInputCopy(src) {
    const { width, height } = src;
    const d = src.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, width, height).data;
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
    const w = maxX - minX + 1;
    const h = maxY - minY + 1;

    // 그림이 있는 곳은 모두 검정, 나머지는 투명인 '선 모양'
    const ink = document.createElement('canvas');
    ink.width = w;
    ink.height = h;
    const inkCtx = ink.getContext('2d');
    const part = inkCtx.createImageData(w, h);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const si = ((minY + y) * width + (minX + x)) * 4;
        part.data[(y * w + x) * 4 + 3] = isOutside(d, si) ? 0 : 255; // 색은 0,0,0(검정) 그대로
      }
    }
    inkCtx.putImageData(part, 0, 0);

    // 긴 쪽에 맞춘 정사각형 + 여유, 가운데에 놓기 (아직 배경 없음)
    const side = Math.max(w, h) * (1 + PAD_RATIO * 2);
    const k = INPUT_SIZE / side;
    const placed = document.createElement('canvas');
    placed.width = INPUT_SIZE;
    placed.height = INPUT_SIZE;
    const p = placed.getContext('2d', { willReadFrequently: true });
    p.imageSmoothingQuality = 'high';
    p.drawImage(ink, (INPUT_SIZE - w * k) / 2, (INPUT_SIZE - h * k) / 2, w * k, h * k);

    // 선 굵기를 재서, 가늘면 TARGET_STROKE까지 두껍게 한다 (조금씩 옮겨 겹쳐 그리기).
    // 굵은 선을 가늘게 하는 것은 하지 않는다: 작은 그림의 눈·수염이 지워져 오히려 틀렸다 (10/31 실험).
    const before = strokeWidth(p);
    const r = Math.max(0, Math.min(12, Math.round((TARGET_STROKE - before) / 2)));
    const out = document.createElement('canvas');
    out.width = INPUT_SIZE;
    out.height = INPUT_SIZE;
    const o = out.getContext('2d');
    o.fillStyle = '#ffffff';
    o.fillRect(0, 0, INPUT_SIZE, INPUT_SIZE);
    for (let dy = -r; dy <= r; dy++) {
      for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dy * dy <= r * r) o.drawImage(placed, dx, dy);
      }
    }
    out.dataset.stroke = `${before.toFixed(0)}px → ${(before + r * 2).toFixed(0)}px`;
    return out;
  }

  // 선 굵기 어림: 굵기 ≈ 2 × (선 넓이) ÷ (선 테두리 길이)
  function strokeWidth(ctx2d) {
    const n = INPUT_SIZE;
    const d = ctx2d.getImageData(0, 0, n, n).data;
    const on = (x, y) => x >= 0 && y >= 0 && x < n && y < n && d[(y * n + x) * 4 + 3] >= 128;
    let area = 0, edge = 0;
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        if (!on(x, y)) continue;
        area++;
        if (!on(x - 1, y) || !on(x + 1, y) || !on(x, y - 1) || !on(x, y + 1)) edge++;
      }
    }
    return edge ? (2 * area) / edge : 0;
  }

  // ---- 인식 ----
  // 돌려주는 것: { group: '동물'|'식물'|'기타', score: 0~1, top: [{ label, confidence, group }], ms, copy }
  // 그림이 비어 있으면 null. 모델을 못 불러오면 오류(code 포함)를 던진다.
  async function recognize(canvas) {
    const copy = makeInputCopy(canvas);
    if (!copy) return null;
    const c = await load();
    const start = performance.now();
    const results = await c.classify(copy, TOP_K);
    const ms = Math.round(performance.now() - start);

    // 상위 5개 점수를 분류별로 더해서, 동물·식물 중 큰 쪽이 40% 이상이면 그 분류, 아니면 기타
    const top = results.map((r) => ({ label: r.label, confidence: r.confidence, group: groupOf(r.label) }));
    const sums = { 동물: 0, 식물: 0 };
    for (const t of top) if (t.group in sums) sums[t.group] += t.confidence;
    const best = sums.동물 >= sums.식물 ? '동물' : '식물';
    const score = sums[best];
    return { group: score >= MIN_SCORE ? best : '기타', score, top, ms, copy };
  }

  return { load, isReady, recognize, makeInputCopy, groupOf, GROUPS, MIN_SCORE };
})();
