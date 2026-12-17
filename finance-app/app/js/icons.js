// Belanja: simple line icons drawn for this app (24×24 grid, stroke only).

const P = {
  home: 'M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z',
  list: 'M8 6h13M8 12h13M8 18h13M3.5 6h.01M3.5 12h.01M3.5 18h.01',
  plus: 'M12 5v14M5 12h14',
  inbox: 'M22 12h-6l-2 3h-4l-2-3H2M5.5 5h13L22 12v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z',
  more: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z',
  back: 'M15 18l-6-6 6-6',
  next: 'M9 18l6-6-6-6',
  down: 'M6 9l6 6 6-6',
  search: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3',
  filter: 'M3 5h18l-7 8v6l-4 2v-8z',
  close: 'M6 6l12 12M18 6L6 18',
  check: 'M5 12.5l4.5 4.5L19 7',
  trash: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3',
  copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
  camera: 'M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z',
  clip: 'M20 11.5l-8.5 8.5a5 5 0 0 1-7-7L13 4.5a3.5 3.5 0 0 1 5 5l-8.5 8.5a2 2 0 0 1-3-3L14 7.5',
  tag: 'M3 12V4h8l10 10-8 8zM7.5 7.5h.01',
  repeat: 'M17 2l3 3-3 3M4 11V9a4 4 0 0 1 4-4h12M7 22l-3-3 3-3M20 13v2a4 4 0 0 1-4 4H4',
  calendar: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
  chart: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  wallet: 'M3 7h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM3 7l12-3v3M16 13.5h.01',
  card: 'M2 6h20v12H2zM2 10h20M6 15h4',
  bank: 'M3 10l9-6 9 6M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 20h18',
  cash: 'M2 7h20v10H2zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM6 12h.01M18 12h.01',
  phone: 'M7 2h10v20H7zM11 18h2',
  target: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
  bell: 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0',
  lock: 'M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4',
  cloud: 'M7 18a5 5 0 0 1-.5-10A6 6 0 0 1 18 9a4.5 4.5 0 0 1-.5 9z',
  download: 'M12 4v11M7 10l5 5 5-5M4 20h16',
  upload: 'M12 20V9M7 14l5-5 5 5M4 4h16',
  edit: 'M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4',
  spark: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z',
  refresh: 'M20 11a8 8 0 0 0-14.5-4.5L3 9M3 4v5h5M4 13a8 8 0 0 0 14.5 4.5L21 15M21 20v-5h-5',
  sliders: 'M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4',
  split: 'M6 3v6a6 6 0 0 0 6 6h0a6 6 0 0 1 6 6M18 3v6a6 6 0 0 1-3 5.2',
  swap: 'M7 4L3 8l4 4M3 8h14M17 12l4 4-4 4M21 16H7',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v6M12 7.5h.01',
  warn: 'M12 3l10 18H2zM12 10v5M12 18h.01',
  folder: 'M3 6h6l2 2h10v11H3z',
  user: 'M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 21a8 8 0 0 1 16 0',
  receipt: 'M6 3h12v18l-2-1.5L14 21l-2-1.5L10 21l-2-1.5L6 21zM9 8h6M9 12h6M9 16h3',
  moon: 'M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z',
  menu: 'M4 6h16M4 12h16M4 18h16',
  // Category pictures
  fuel: 'M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h14M7 9h6M15 8l3 3v6a1.5 1.5 0 0 0 3 0V9l-3-3',
  food: 'M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M17 21V3c-2.5 1.5-3 5-3 9h3',
  coffee: 'M4 9h12v5a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5zM16 11h2a2 2 0 0 1 0 4h-2M8 3v3M12 3v3',
  bag: 'M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2',
  cart: 'M3 4h2l2.5 11h10L20 7H6.5M9 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2zM17 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2z',
  car: 'M5 15l1.6-5A2 2 0 0 1 8.5 8.6h7a2 2 0 0 1 1.9 1.4L19 15M4 15h16v4H4zM7 19v2M17 19v2M7.5 17h.01M16.5 17h.01',
  road: 'M8 3L5 21M16 3l3 18M12 4v3M12 10v3M12 16v3',
  bus: 'M6 4h12a1 1 0 0 1 1 1v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a1 1 0 0 1 1-1zM5 11h14M8 21l1.5-3M16 21l-1.5-3M8.5 14.5h.01M15.5 14.5h.01',
  wrench: 'M15 4a4 4 0 0 0-3.6 5.7L4 17v3h3l7.3-7.4A4 4 0 1 0 15 4z',
  film: 'M4 4h16v16H4zM8 4v16M16 4v16M4 8h4M4 12h4M4 16h4M16 8h4M16 12h4M16 16h4',
  game: 'M6 9h12a3 3 0 0 1 3 3v2a3 3 0 0 1-5.2 2L14 15h-4l-1.8 1A3 3 0 0 1 3 14v-2a3 3 0 0 1 3-3zM8 11v3M6.5 12.5h3M15.5 12h.01M17.5 13.5h.01',
  play: 'M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM10 9l5 3-5 3z',
  shirt: 'M8 4L4 7l2 4 2-1v10h8V10l2 1 2-4-4-3a4 4 0 0 1-8 0z',
  bolt: 'M13 3L5 14h6l-1 7 8-11h-6z',
  drop: 'M12 3c3.5 4.5 6 7.8 6 11a6 6 0 0 1-12 0c0-3.2 2.5-6.5 6-11z',
  wifi: 'M2 9a15 15 0 0 1 20 0M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M12 19.5h.01',
  health: 'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',
  gift: 'M4 10h16v10H4zM3 7h18v3H3zM12 7v13M12 7c-1.5-3-5-3-5-1s3 1 5 1M12 7c1.5-3 5-3 5-1s-3 1-5 1',
  heart: 'M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z',
  users: 'M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20a6 6 0 0 1 12 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 3 6',
  book: 'M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2zM4 19V5M8 7h7',
  briefcase: 'M4 7h16v12H4zM9 7V5h6v2M4 12h16',
  coins: 'M12 4c4 0 7 1.3 7 3s-3 3-7 3-7-1.3-7-3 3-3 7-3zM5 7v5c0 1.7 3 3 7 3s7-1.3 7-3V7M5 12v5c0 1.7 3 3 7 3s7-1.3 7-3v-5',
  plane: 'M3 13l7-2 4-7h2l-1 7 5 1v2l-5 1 1 7h-2l-4-7-7-2z',
};

export function icon(name, size = 22, extra = '') {
  const d = P[name] || P.info;
  return `<svg class="ic ${extra}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
}

export const ACCOUNT_ICON = { bank: 'bank', cash: 'cash', credit: 'card', ewallet: 'phone', savings: 'bank', investment: 'chart', loan: 'card', other: 'wallet' };

// A picture for a category, worked out from its name (or its group's name). null when nothing fits.
const CATEGORY_ICONS = [
  [/fuel|petrol|minyak/, 'fuel'],
  [/\btol+\b|toll/, 'road'],
  [/parking|parkir/, 'car'],
  [/public transport|transit|train|\bbus\b|mrt|lrt|grab|e-?hailing|taxi/, 'bus'],
  [/mainten|servic|repair|servis/, 'wrench'],
  [/\bcar\b|transport|vehicle|kereta/, 'car'],
  [/coffee|\btea\b|kopi|snack/, 'coffee'],
  [/take ?away|delivery/, 'bag'],
  [/grocer|market|pasar|runcit/, 'cart'],
  [/dining|food|makan|restaurant|meal|lunch|dinner|breakfast/, 'food'],
  [/movie|film|cinema|wayang|entertain/, 'film'],
  [/game/, 'game'],
  [/subscri|netflix|spotify|stream|ai tools?/, 'play'],
  [/cloth|shirt|baju|fashion/, 'shirt'],
  [/gadget|phone|electronic|device/, 'phone'],
  [/e-?shop|online|shopee|lazada/, 'cart'],
  [/shopping|household/, 'bag'],
  [/electric|tnb|tenaga/, 'bolt'],
  [/water|\bair\b/, 'drop'],
  [/internet|\bdata\b|wifi|unifi|telco|mobile/, 'wifi'],
  [/rent|house|housing|\bhome\b|mortgage|rumah/, 'home'],
  [/medic|health|clinic|pharma|dentis|doctor|hospital|\bself\b/, 'health'],
  [/gift|hadiah|birthday/, 'gift'],
  [/charity|donat|zakat|sedekah|infaq/, 'heart'],
  [/personal|self ?care|beauty|grooming|salon|barber|haircut/, 'user'],
  [/family|keluarga|parent|kids/, 'users'],
  [/dating|healing|outing|leisure/, 'heart'],
  [/\bedu|book|course|certificate|school|class|tuition/, 'book'],
  [/salary|employer|gaji|bonus|allowance|wage/, 'briefcase'],
  [/invest|saving|\basb\b|tabung|crypto|wahed/, 'coins'],
  [/loan|debt|credit|pay ?later|ptptn|mara/, 'card'],
  [/government|kwsp|\bstr\b|\btax|cukai/, 'bank'],
  [/travel|vacation|holiday|trip|flight/, 'plane'],
  [/claim|repayment|refund|cashback/, 'receipt'],
  [/sell|freelance|side income|income/, 'cash'],
  [/to do|to buy|equipment/, 'tag'],
];

export function categoryIcon(name, parentName = '') {
  for (const text of [name, parentName]) {
    const n = String(text || '').toLowerCase();
    if (!n) continue;
    for (const [rx, ic] of CATEGORY_ICONS) if (rx.test(n)) return ic;
  }
  return null;
}
