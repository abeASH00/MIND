// Kuat — hand-drawn muscle map (front and back) and the exercise photo player.
// Pure SVG/HTML strings: no images needed for the map, works offline.
import { PHOTOS, MUSCLES, KETTLEBELL_PHOTOS } from './exercise-media.js';
export const photoNote = (ex) => (ex && KETTLEBELL_PHOTOS.has(ex.id) ? 'The photo shows a kettlebell. Do exactly the same with a dumbbell.' : '');
import { esc } from './ui.js';

// Friendly names for the muscle groups.
export const MUSCLE_NAMES = {
  chest: 'Chest', shoulders: 'Shoulders', biceps: 'Biceps', triceps: 'Triceps', forearms: 'Forearms',
  abdominals: 'Abs', traps: 'Traps', lats: 'Lats', 'middle back': 'Upper back', 'lower back': 'Lower back',
  glutes: 'Glutes', quadriceps: 'Thighs (front)', hamstrings: 'Thighs (back)', calves: 'Calves',
};

// Fallback for exercises without a muscle list (your own custom ones).
const PART_MUSCLES = {
  chest: { p: ['chest'], s: ['shoulders', 'triceps'] },
  back: { p: ['lats', 'middle back'], s: ['biceps', 'traps'] },
  shoulders: { p: ['shoulders'], s: ['traps', 'triceps'] },
  biceps: { p: ['biceps'], s: ['forearms'] },
  triceps: { p: ['triceps'], s: ['chest'] },
  legs: { p: ['quadriceps'], s: ['glutes', 'hamstrings', 'calves'] },
  glutes: { p: ['glutes'], s: ['hamstrings'] },
  core: { p: ['abdominals'], s: ['lower back'] },
  full: { p: ['quadriceps', 'shoulders'], s: ['glutes', 'abdominals', 'triceps'] },
};

export function musclesFor(ex) {
  if (!ex) return { p: [], s: [] };
  return MUSCLES[ex.id] || PART_MUSCLES[ex.part] || { p: [], s: [] };
}

// Left half of each figure (viewer's left). The right half is a mirror copy.
// viewBox per figure: 0 0 200 410, centre line x=100.
const SIL = 'M100,54 L91,55 C85,61 72,61 61,63 C47,66 40,80 42,100 C38,120 37,138 41,150 C36,170 36,190 39,206 C39,216 42,224 48,224 C55,224 57,215 54,206 C58,188 62,168 60,150 C64,134 64,118 63,106 L66,114 C66,142 68,172 72,202 C65,232 63,282 69,322 C63,350 65,380 71,398 C71,405 77,407 91,407 C93,402 91,397 90,394 C94,370 94,346 92,324 C98,290 100,250 100,228 Z';
const FRONT = {
  traps: 'M93,57 C88,62 82,64 74,66 L99,69 L99,58 Z',
  shoulders: 'M63,65 C50,66 44,79 46,97 L59,99 C61,85 66,75 77,69 Z',
  chest: 'M99,71 L79,70 C67,75 62,87 64,101 C76,112 92,112 99,106 Z',
  biceps: 'M46,101 C42,117 42,132 46,145 L58,145 C62,131 62,115 60,101 Z',
  forearms: 'M44,149 C40,168 40,186 42,203 L52,203 C57,186 59,166 58,149 Z',
  abdominals: 'M98,112 L85,112 C83,140 83,170 87,197 L98,201 Z',
  obliques: 'M82,113 C71,114 67,122 67,138 C67,160 71,180 84,197 C80,170 80,140 82,113 Z',
  quadriceps: 'M98,214 L75,210 C67,240 67,280 74,318 L90,318 C96,290 99,250 98,214 Z',
  calves: 'M74,328 C68,350 70,378 76,394 L87,394 C92,370 92,346 88,328 Z',
};
const BACK = {
  traps: 'M99,52 L92,56 C86,62 78,66 70,68 C80,76 92,92 99,112 Z',
  shoulders: 'M63,65 C50,66 44,79 46,97 L59,99 C61,85 66,75 72,70 Z',
  'middle back': 'M97,98 C91,92 84,86 76,80 C72,92 74,106 80,116 L97,124 Z',
  lats: 'M64,100 C66,128 76,150 92,166 L98,166 L98,128 L80,120 C73,112 70,104 72,86 Z',
  'lower back': 'M98,170 L89,168 C85,180 85,192 87,200 L98,203 Z',
  triceps: 'M46,101 C42,117 42,132 46,145 L58,145 C62,131 62,115 60,101 Z',
  forearms: 'M44,149 C40,168 40,186 42,203 L52,203 C57,186 59,166 58,149 Z',
  glutes: 'M99,207 L80,205 C68,213 66,237 72,253 C84,259 96,255 99,247 Z',
  hamstrings: 'M98,260 L74,258 C68,282 70,302 76,320 L90,320 C96,300 98,282 98,260 Z',
  calves: 'M74,328 C65,346 67,368 76,384 L88,384 C94,366 92,342 88,328 Z',
};

function level(name, hit) {
  if (typeof hit === 'function') return hit(name);
  if (hit.p.includes(name)) return 2;
  if (hit.s.includes(name)) return 1;
  return 0;
}

function figure(parts, hit, dx, label, uid) {
  const g = Object.entries(parts).map(([name, d]) => {
    const key = name === 'obliques' ? 'abdominals' : name;
    const lv = level(key, hit);
    return `<path d="${d}" class="m m${lv}"><title>${esc(MUSCLE_NAMES[key] || key)}</title></path>`;
  }).join('');
  return `<g transform="translate(${dx},0)">
    <g><path d="${SIL}" class="sil"/>${g}</g>
    <g transform="translate(200,0) scale(-1,1)"><path d="${SIL}" class="sil"/>${g}</g>
    <ellipse cx="100" cy="28" rx="15" ry="19" class="sil"/>
    <text x="100" y="430" text-anchor="middle" class="ml">${label}</text></g>`;
}

let n = 0;
// hit: {p:[...], s:[...]} or a function name -> 0..4 (heat map)
export function bodyMap(hit, { heat = false, cls = '' } = {}) {
  const id = `bm${++n}`;
  return `<svg class="bodymap ${heat ? 'heat' : ''} ${cls}" viewBox="0 0 420 440" role="img" aria-label="Muscle map, front and back">
    ${figure(FRONT, hit, 0, 'Front', id + 'f')}${figure(BACK, hit, 220, 'Back', id + 'b')}</svg>`;
}

// Moving photo: two frames that cross-fade, so you see the start and end of the move.
export const hasPhoto = (ex) => !!ex && PHOTOS.has(ex.id);
export function photoPlayer(ex, { cls = '' } = {}) {
  if (!hasPhoto(ex)) return '';
  const src = (i) => `img/exercises/${encodeURIComponent(ex.id)}-${i}.webp`;
  return `<div class="photo-play ${cls}"><img src="${src(0)}" alt="${esc(ex.name)}: start position" loading="lazy" decoding="async"><img class="b" src="${src(1)}" alt="${esc(ex.name)}: end position" loading="lazy" decoding="async"></div>`;
}
export function photoThumb(ex) {
  if (!hasPhoto(ex)) return '';
  return `<img class="thumb" src="img/exercises/${encodeURIComponent(ex.id)}-1.webp" alt="" loading="lazy" decoding="async">`;
}
