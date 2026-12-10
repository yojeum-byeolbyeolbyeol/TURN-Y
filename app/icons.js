/*
 * TURN'Y 아이콘 모음 (12/10) — 모두 직접 그린 SVG. 외부 아이콘 세트·이모지 이미지·유명 캐릭터는 쓰지 않는다.
 * 공통 스타일: 둥근 모양, 두꺼운 진한 회색 외곽선, 파스텔 느낌(흰 반짝임·분홍 볼), 작은 웃는 얼굴.
 * 바탕은 어느 펜인지 알아보게 펜 색 그대로. 얼굴·번호 색은 바탕과 더 잘 보이는 쪽(흰색 / 진한 회색)을 고른다.
 * 쓰는 곳: 칠판 ✓(star), 펜 꽂이(crayon, zz), 순번 배지(cloud), 말풍선(.icon-bubble), 관리자 버튼(bell, door, cross).
 * 미리보기: app/icons_preview.html
 * 인터넷 주소를 불러오지 않는다 (서버 없이·인터넷 없이 동작).
 */
(function () {
  // ===== 공통 스타일: 여기만 바꾸면 모든 아이콘이 바뀐다 =====
  const OUTLINE = '#4a4a4a';    // 외곽선·어두운 얼굴 색
  const LIGHT_INK = '#ffffff';  // 어두운 바탕(검정·갈색 등) 위 얼굴·번호 색
  const CHEEK = '#ff9fb5';      // 볼터치 (파스텔 분홍)
  const SHINE = 'rgba(255,255,255,0.55)'; // 흰 반짝임
  const HALO = '#ffffff';       // 바깥 흰 테두리 (흰 화면·그림 위에서도 잘 보이게)

  // 바탕색 위에서 흰색과 진한 회색 중 더 잘 보이는(대비가 큰) 쪽 (WCAG 대비 계산)
  function lum(hex) {
    const h = hex.replace('#', '');
    const v = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
      .map((c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)));
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function contrast(a, b) {
    const x = lum(a);
    const y = lum(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }
  function inkFor(color) {
    return contrast(color, LIGHT_INK) >= contrast(color, OUTLINE) ? LIGHT_INK : OUTLINE;
  }

  // 웃는 얼굴: (cx, cy) 가운데, s = 크기(눈 사이 거리의 절반쯤)
  function face(cx, cy, s, ink, cheeks = true) {
    const eye = Math.max(1.2, s * 0.28);
    let out = `<circle cx="${cx - s}" cy="${cy}" r="${eye}" fill="${ink}"/>`
      + `<circle cx="${cx + s}" cy="${cy}" r="${eye}" fill="${ink}"/>`
      + `<path d="M${cx - s * 0.55} ${cy + s * 0.75} Q${cx} ${cy + s * 1.45} ${cx + s * 0.55} ${cy + s * 0.75}" `
      + `fill="none" stroke="${ink}" stroke-width="${Math.max(1.2, s * 0.3)}" stroke-linecap="round"/>`;
    if (cheeks) {
      out += `<ellipse cx="${cx - s * 1.55}" cy="${cy + s * 0.75}" rx="${s * 0.45}" ry="${s * 0.3}" fill="${CHEEK}" opacity="0.85"/>`
        + `<ellipse cx="${cx + s * 1.55}" cy="${cy + s * 0.75}" rx="${s * 0.45}" ry="${s * 0.3}" fill="${CHEEK}" opacity="0.85"/>`;
    }
    return out;
  }
  const svg = (viewBox, body, extra = '') =>
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" ${extra} aria-hidden="true" focusable="false">${body}</svg>`;

  // ===== ✓ 버튼: 펜 색 별 + 웃는 얼굴 (viewBox 100×100, 버튼 72px에 꽉 차게) =====
  function star(color) {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const r = i % 2 ? 21 : 42;
      const a = -Math.PI / 2 + (i * Math.PI) / 5;
      pts.push(`${(50 + r * Math.cos(a)).toFixed(1)},${(54 + r * Math.sin(a)).toFixed(1)}`);
    }
    const p = pts.join(' ');
    const ink = inkFor(color);
    return svg('0 0 100 100',
      `<polygon points="${p}" fill="none" stroke="${HALO}" stroke-width="16" stroke-linejoin="round"/>`
      + `<polygon points="${p}" fill="${color}" stroke="${OUTLINE}" stroke-width="7" stroke-linejoin="round"/>`
      + `<ellipse cx="38" cy="40" rx="6" ry="4" fill="${SHINE}" transform="rotate(-30 38 40)"/>`
      + face(50, 55, 7, ink));
  }

  // ===== 펜 꽂이: 펜 색 크레용 + 몸통에 번호 (viewBox 40×56) =====
  function crayon(color, no) {
    const ink = inkFor(color);
    return svg('0 0 40 56',
      // 뾰족한 머리 (끝은 둥글게)
      `<path d="M13 17 L18 5 Q20 1.5 22 5 L27 17 Z" fill="${color}" stroke="${OUTLINE}" stroke-width="2.6" stroke-linejoin="round"/>`
      // 둥근 몸통
      + `<rect x="8" y="16" width="24" height="37" rx="7" fill="${color}" stroke="${OUTLINE}" stroke-width="2.6"/>`
      // 종이 띠 (파스텔: 살짝 밝게)
      + `<rect x="9.3" y="20" width="21.4" height="4" fill="${SHINE}"/>`
      + `<rect x="11" y="27" width="3" height="20" rx="1.5" fill="${SHINE}"/>`
      + face(20, 30, 3.6, ink, false)
      + `<text x="20" y="48.5" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="900" fill="${ink}">${no}</text>`);
  }

  // 사용 중인 펜: 작은 'zZ' (잠자는 표시)
  function zz() {
    return svg('0 0 26 20',
      `<text x="2" y="17" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="900" `
      + `fill="${OUTLINE}" stroke="${HALO}" stroke-width="3" paint-order="stroke">z</text>`
      + `<text x="10" y="13" font-family="system-ui, -apple-system, sans-serif" font-size="14" font-weight="900" `
      + `fill="${OUTLINE}" stroke="${HALO}" stroke-width="3" paint-order="stroke">Z</text>`);
  }

  // ===== 순번 배지: 펜 색 구름 (숫자는 위에 글자로 얹는다. 숫자가 길어지면 옆으로 늘어남) =====
  const CLOUD_D = 'M24 62 A16 16 0 0 1 19 32 A22 22 0 0 1 58 15 A20 20 0 0 1 96 24 A20 20 0 0 1 99 62 C80 68 42 68 24 62 Z';
  function cloud(color) {
    return svg('0 0 120 72',
      `<path d="${CLOUD_D}" fill="none" stroke="${HALO}" stroke-width="6" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`
      + `<path d="${CLOUD_D}" fill="${color}" stroke="${OUTLINE}" stroke-width="3" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`
      + `<ellipse cx="44" cy="28" rx="9" ry="4.5" fill="${SHINE}" transform="rotate(-15 44 28)"/>`,
      'preserveAspectRatio="none" class="icon-cloud"');
  }

  // ===== 관리자 화면 버튼 앞 작은 아이콘 (viewBox 24×24, 20px로 보임) =====
  function bell() { // [호출]: 종
    return svg('0 0 24 24',
      `<path d="M12 3.5 C7.5 3.5 6 7 6 10.5 L6 14 L4 17.5 L20 17.5 L18 14 L18 10.5 C18 7 16.5 3.5 12 3.5 Z" fill="#ffe28a" stroke="${OUTLINE}" stroke-width="1.8" stroke-linejoin="round"/>`
      + `<circle cx="12" cy="19.6" r="2" fill="#ffe28a" stroke="${OUTLINE}" stroke-width="1.6"/>`
      + face(12, 11, 2, OUTLINE, false));
  }
  function door() { // [입장]: 문
    return svg('0 0 24 24',
      `<rect x="5" y="2.5" width="14" height="19" rx="4" fill="#f3c89b" stroke="${OUTLINE}" stroke-width="1.8"/>`
      + `<circle cx="15.5" cy="13" r="1.4" fill="${OUTLINE}"/>`
      + face(11, 8.5, 1.8, OUTLINE, false));
  }
  function cross() { // [취소]: ✕
    return svg('0 0 24 24',
      `<circle cx="12" cy="12" r="9.5" fill="#ffc9c9" stroke="${OUTLINE}" stroke-width="1.8"/>`
      + `<path d="M8.5 8.5 L15.5 15.5 M15.5 8.5 L8.5 15.5" stroke="${OUTLINE}" stroke-width="2.4" stroke-linecap="round"/>`);
  }

  // ===== 같이 쓰는 모양 (말풍선·튀는 모션·아이콘 크기). 앱과 미리보기가 같은 모양을 쓰게 여기서 넣는다 =====
  const CSS = `
  .icon-bubble { position: relative; background: #fff; border: 4px solid ${OUTLINE}; border-radius: 28px; }
  .icon-bubble::after { /* 아래쪽 꼬리 */
    content: ''; position: absolute; left: 50%; bottom: -13px; width: 20px; height: 20px; margin-left: -10px;
    background: #fff; border-right: 4px solid ${OUTLINE}; border-bottom: 4px solid ${OUTLINE};
    border-bottom-right-radius: 6px; transform: rotate(45deg);
  }
  .icon-btn { display: inline-flex; align-items: center; justify-content: center; gap: 6px; border-radius: 24px; }
  .icon-btn svg { width: 20px; height: 20px; flex: none; }
  @keyframes iconPop { 0% { scale: 1; } 40% { scale: 1.25; } 70% { scale: 0.95; } 100% { scale: 1; } }
  .icon-pop { animation: iconPop 0.25s ease-out; }
  @media (prefers-reduced-motion: reduce) { .icon-pop { animation: none; } }
  `;
  function injectCss() {
    if (document.getElementById('turny-icons-css')) return;
    const st = document.createElement('style');
    st.id = 'turny-icons-css';
    st.textContent = CSS;
    document.head.append(st);
  }

  window.Icons = { OUTLINE, LIGHT_INK, inkFor, contrast, star, crayon, zz, cloud, bell, door, cross, injectCss, POP_MS: 250 };
})();
