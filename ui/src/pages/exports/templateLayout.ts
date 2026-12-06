// Generated from docs/HTML Template.html (screens 22, 27, 28). Layout only.
// Data-bearing copy is replaced by a slot name; the page fills slots from the API.
// Header and sub-navigation (y < 150) belong to the app shell and are not emitted.

export interface LayoutText {
  x: number;
  y: number;
  w: number;
  h: number;
  font: string;
  size: number;
  weight: number;
  color: string;
  text?: string;
  slot?: string;
}

export interface LayoutScreen {
  height: number;
  shapes: readonly (readonly [fill: string, d: string])[];
  texts: readonly LayoutText[];
}

export const REPORTS_LAYOUT: LayoutScreen = {
  height: 1010,
  shapes: [
    ["#eef2ed", "M82 323L369 323C378.94 323 387 331.06 387 341L387 888C387 897.94 378.94 906 369 906L82 906C72.06 906 64 897.94 64 888L64 341C64 331.06 72.06 323 82 323"],
    ["#bdccc6", "M82 323L82 324L369 324L369 323L369 322L82 322L82 323M387 341L386 341L386 888L387 888L388 888L388 341L387 341M369 906L369 905L82 905L82 906L82 907L369 907L369 906M64 888L65 888L65 341L64 341L63 341L63 888L64 888M82 906L82 905C72.61 905 65 897.39 65 888L64 888L63 888C63 898.49 71.51 907 82 907L82 906M387 888L386 888C386 897.39 378.39 905 369 905L369 906L369 907C379.49 907 388 898.49 388 888L387 888M369 323L369 324C378.39 324 386 331.61 386 341L387 341L388 341C388 330.51 379.49 322 369 322L369 323M82 323L82 322C71.51 322 63 330.51 63 341L64 341L65 341C65 331.61 72.61 324 82 324L82 323"],
    ["#e9dcff", "M108 405L234 405C245.6 405 255 414.4 255 426C255 437.6 245.6 447 234 447L108 447C96.4 447 87 437.6 87 426C87 414.4 96.4 405 108 405"],
    ["#202722", "M108 405L108 406L234 406L234 405L234 404L108 404L108 405M234 447L234 446L108 446L108 447L108 448L234 448L234 447M108 447L108 446C96.95 446 88 437.05 88 426L87 426L86 426C86 438.15 95.85 448 108 448L108 447M255 426L254 426C254 437.05 245.05 446 234 446L234 447L234 448C246.15 448 256 438.15 256 426L255 426M234 405L234 406C245.05 406 254 414.95 254 426L255 426L256 426C256 413.85 246.15 404 234 404L234 405M108 405L108 404C95.85 404 86 413.85 86 426L87 426L88 426C88 414.95 96.95 406 108 406L108 405"],
    ["#bdccc6", "M87 594L364 594L364 595L87 595L87 594"],
    ["#ffffff", "M428 323L992 323C1001.94 323 1010 331.06 1010 341L1010 888C1010 897.94 1001.94 906 992 906L428 906C418.06 906 410 897.94 410 888L410 341C410 331.06 418.06 323 428 323"],
    ["#bdccc6", "M428 323L428 324L992 324L992 323L992 322L428 322L428 323M1010 341L1009 341L1009 888L1010 888L1011 888L1011 341L1010 341M992 906L992 905L428 905L428 906L428 907L992 907L992 906M410 888L411 888L411 341L410 341L409 341L409 888L410 888M428 906L428 905C418.61 905 411 897.39 411 888L410 888L409 888C409 898.49 417.51 907 428 907L428 906M1010 888L1009 888C1009 897.39 1001.39 905 992 905L992 906L992 907C1002.49 907 1011 898.49 1011 888L1010 888M992 323L992 324C1001.39 324 1009 331.61 1009 341L1010 341L1011 341C1011 330.51 1002.49 322 992 322L992 323M428 323L428 322C417.51 322 409 330.51 409 341L410 341L411 341C411 331.61 418.61 324 428 324L428 323"],
    ["#bdccc6", "M436 386L984 386L984 387L436 387L436 386"],
    ["#bdccc6", "M436 573L982 573L982 574L436 574L436 573"],
    ["#bdccc6", "M436 826L981 826L981 827L436 827L436 826"],
    ["#e9dcff", "M1051 323L1358 323C1367.94 323 1376 331.06 1376 341L1376 888C1376 897.94 1367.94 906 1358 906L1051 906C1041.06 906 1033 897.94 1033 888L1033 341C1033 331.06 1041.06 323 1051 323"],
    ["#bdccc6", "M1051 323L1051 324L1358 324L1358 323L1358 322L1051 322L1051 323M1376 341L1375 341L1375 888L1376 888L1377 888L1377 341L1376 341M1358 906L1358 905L1051 905L1051 906L1051 907L1358 907L1358 906M1033 888L1034 888L1034 341L1033 341L1032 341L1032 888L1033 888M1051 906L1051 905C1041.61 905 1034 897.39 1034 888L1033 888L1032 888C1032 898.49 1040.51 907 1051 907L1051 906M1376 888L1375 888C1375 897.39 1367.39 905 1358 905L1358 906L1358 907C1368.49 907 1377 898.49 1377 888L1376 888M1358 323L1358 324C1367.39 324 1375 331.61 1375 341L1376 341L1377 341C1377 330.51 1368.49 322 1358 322L1358 323M1051 323L1051 322C1040.51 322 1032 330.51 1032 341L1033 341L1034 341C1034 331.61 1041.61 324 1051 324L1051 323"],
    ["#202722", "M1077 496L1199 496C1210.6 496 1220 505.4 1220 517C1220 528.6 1210.6 538 1199 538L1077 538C1065.4 538 1056 528.6 1056 517C1056 505.4 1065.4 496 1077 496"],
    ["#ffffff", "M1077 562L1226 562C1237.6 562 1247 571.4 1247 583C1247 594.6 1237.6 604 1226 604L1077 604C1065.4 604 1056 594.6 1056 583C1056 571.4 1065.4 562 1077 562"],
    ["#bdccc6", "M1056 657L1349 657L1349 658L1056 658L1056 657"],
    ["#bdccc6", "M64 941L1376 941L1376 942L64 942L64 941"],
  ],
  texts: [
    { x: 64, y: 156, w: 197.88, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "REPORTS" },
    { x: 62, y: 181, w: 683.52, h: 66.96, font: 'Lilita One', size: 54, weight: 400, color: '#202722', text: "Prepare the review package" },
    { x: 65, y: 257, w: 621.65, h: 24.8, font: 'Hanken Grotesk', size: 20, weight: 400, color: '#50605a', text: "Preview the officer’s draft and its source references before exporting." },
    { x: 90, y: 347, w: 175.19, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', text: "Include in draft" },
    { x: 104, y: 415.5, w: 136.47, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 700, color: '#202722', text: "✓  Confirmed only" },
    { x: 87, y: 472, w: 256.3, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', slot: "includedLine" },
    { x: 87, y: 495, w: 225.68, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "the current review decision." },
    { x: 436, y: 350, w: 315, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#ae351d', text: "MACHINE-GENERATED — FOR OFFICER REVIEW" },
    { x: 436, y: 411, w: 173.9, h: 18.6, font: 'IBM Plex Mono', size: 15, weight: 500, color: '#202722', slot: "code" },
    { x: 435, y: 456, w: 369.76, h: 42.16, font: 'Happy Monkey', size: 34, weight: 400, color: '#202722', text: "Draft observation letter" },
    { x: 436, y: 520, w: 334.98, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', slot: "subject" },
    { x: 1059, y: 347, w: 132.13, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', text: "Export files" },
    { x: 1056, y: 402, w: 278.44, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "File names carry the project code" },
    { x: 1056, y: 425, w: 104.7, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "and revision." },
    { x: 1073, y: 506.5, w: 132.86, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 700, color: '#ffffff', text: "Letter · DOCX" },
    { x: 1073, y: 572.5, w: 159.34, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 700, color: '#202722', text: "Workbook · XLSX" },
    { x: 87, y: 620, w: 119.99, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "EXPORT CONTENTS" },
    { x: 87, y: 657, w: 128.57, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "Source anchors" },
    { x: 87, y: 680, w: 140.08, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "Suggested action" },
    { x: 87, y: 703, w: 128.04, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "Officer decision" },
    { x: 87, y: 726, w: 119.75, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', text: "Review history" },
    { x: 436, y: 598, w: 293.28, h: 27.28, font: 'Hanken Grotesk', size: 22, weight: 400, color: '#202722', slot: "obsTitle" },
    { x: 436, y: 650, w: 546.96, h: 22.32, font: 'Hanken Grotesk', size: 18, weight: 400, color: '#50605a', slot: "obsBody" },
    { x: 1056, y: 682, w: 127.8, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "REVISION COMPARE" },
    { x: 1056, y: 726, w: 88.16, h: 23.56, font: 'Hanken Grotesk', size: 19, weight: 400, color: '#50605a', slot: "revisionNote" },
    { x: 436, y: 849, w: 288.49, h: 17.36, font: 'IBM Plex Mono', size: 14, weight: 500, color: '#202722', text: "Checked by officer  ______________" },
    { x: 64, y: 964, w: 676.4, h: 17.36, font: 'Hanken Grotesk', size: 14, weight: 400, color: '#50605a', text: "Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement." },
    { x: 933, y: 955, w: 299.22, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#202722', slot: "titleBlock" },
    { x: 933, y: 978, w: 311.57, h: 16.12, font: 'Hanken Grotesk', size: 13, weight: 500, color: '#50605a', text: "Drawn by Roadster   ·   Checked by officer  __________" },
  ],
};

export const LETTER_LAYOUT: LayoutScreen = {
  height: 980,
  shapes: [
    ["#ffffff", "M82 322L941 322C950.94 322 959 330.06 959 340L959 844C959 853.94 950.94 862 941 862L82 862C72.06 862 64 853.94 64 844L64 340C64 330.06 72.06 322 82 322"],
    ["#bdccc6", "M82 322L82 323L941 323L941 322L941 321L82 321L82 322M959 340L958 340L958 844L959 844L960 844L960 340L959 340M941 862L941 861L82 861L82 862L82 863L941 863L941 862M64 844L65 844L65 340L64 340L63 340L63 844L64 844M82 862L82 861C72.61 861 65 853.39 65 844L64 844L63 844C63 854.49 71.51 863 82 863L82 862M959 844L958 844C958 853.39 950.39 861 941 861L941 862L941 863C951.49 863 960 854.49 960 844L959 844M941 322L941 323C950.39 323 958 330.61 958 340L959 340L960 340C960 329.51 951.49 321 941 321L941 322M82 322L82 321C71.51 321 63 329.51 63 340L64 340L65 340C65 330.61 72.61 323 82 323L82 322"],
    ["#bdccc6", "M100 622L924 622L924 623L100 623L100 622"],
    ["#dceeff", "M1003 322L1358 322C1367.94 322 1376 330.06 1376 340L1376 844C1376 853.94 1367.94 862 1358 862L1003 862C993.06 862 985 853.94 985 844L985 340C985 330.06 993.06 322 1003 322"],
    ["#bdccc6", "M1003 322L1003 323L1358 323L1358 322L1358 321L1003 321L1003 322M1376 340L1375 340L1375 844L1376 844L1377 844L1377 340L1376 340M1358 862L1358 861L1003 861L1003 862L1003 863L1358 863L1358 862M985 844L986 844L986 340L985 340L984 340L984 844L985 844M1003 862L1003 861C993.61 861 986 853.39 986 844L985 844L984 844C984 854.49 992.51 863 1003 863L1003 862M1376 844L1375 844C1375 853.39 1367.39 861 1358 861L1358 862L1358 863C1368.49 863 1377 854.49 1377 844L1376 844M1358 322L1358 323C1367.39 323 1375 330.61 1375 340L1376 340L1377 340C1377 329.51 1368.49 321 1358 321L1358 322M1003 322L1003 321C992.51 321 984 329.51 984 340L985 340L986 340C986 330.61 993.61 323 1003 323L1003 322"],
    ["#eef2ed", "M1007 409L1352 409L1352 447L1007 447L1007 409"],
    ["#bdccc6", "M1007 507L1352 507L1352 508L1007 508L1007 507"],
    ["#bdccc6", "M1007 567L1352 567L1352 568L1007 568L1007 567"],
    ["#bdccc6", "M1007 627L1352 627L1352 628L1007 628L1007 627"],
    ["#bdccc6", "M1007 687L1352 687L1352 688L1007 688L1007 687"],
    ["#202722", "M1029 754L1134 754C1145.6 754 1155 763.4 1155 775C1155 786.6 1145.6 796 1134 796L1029 796C1017.4 796 1008 786.6 1008 775C1008 763.4 1017.4 754 1029 754"],
    ["#202722", "M1029 754L1029 755L1134 755L1134 754L1134 753L1029 753L1029 754M1134 796L1134 795L1029 795L1029 796L1029 797L1134 797L1134 796M1029 796L1029 795C1017.95 795 1009 786.05 1009 775L1008 775L1007 775C1007 787.15 1016.85 797 1029 797L1029 796M1155 775L1154 775C1154 786.05 1145.05 795 1134 795L1134 796L1134 797C1146.15 797 1156 787.15 1156 775L1155 775M1134 754L1134 755C1145.05 755 1154 763.95 1154 775L1155 775L1156 775C1156 762.85 1146.15 753 1134 753L1134 754M1029 754L1029 753C1016.85 753 1007 762.85 1007 775L1008 775L1009 775C1009 763.95 1017.95 755 1029 755L1029 754"],
    ["#bdccc6", "M64 911L1376 911L1376 912L64 912L64 911"],
  ],
  texts: [
    { x: 64, y: 156, w: 221.32, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "REPORTS   /   EXPORT PREVIEW" },
    { x: 62, y: 181, w: 279.42, h: 66.96, font: 'Lilita One', size: 54, weight: 400, color: '#202722', text: "Draft letter" },
    { x: 65, y: 257, w: 427.95, h: 24.8, font: 'Hanken Grotesk', size: 20, weight: 400, color: '#50605a', slot: "fileLine" },
    { x: 100, y: 347, w: 330.6, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#ae351d', text: "MACHINE-GENERATED — FOR OFFICER REVIEW" },
    { x: 100, y: 405, w: 343.71, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', slot: "obsTitle" },
    { x: 100, y: 470, w: 803.53, h: 27.28, font: 'Hanken Grotesk', size: 22, weight: 400, color: '#50605a', slot: "obsBody" },
    { x: 100, y: 652, w: 431.13, h: 21.08, font: 'IBM Plex Mono', size: 17, weight: 500, color: '#202722', slot: "evidenceA" },
    { x: 100, y: 690, w: 471.91, h: 21.08, font: 'IBM Plex Mono', size: 17, weight: 500, color: '#202722', slot: "evidenceB" },
    { x: 1011, y: 346, w: 161.5, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', text: "Export details" },
    { x: 1019, y: 419, w: 42, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "FIELD" },
    { x: 1159, y: 419, w: 42, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "VALUE" },
    { x: 1019, y: 467, w: 62.99, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Revision" },
    { x: 1159, y: 467, w: 20.92, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', slot: "revision" },
    { x: 1019, y: 527, w: 85.19, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Workspace" },
    { x: 1159, y: 527, w: 64.08, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', slot: "code" },
    { x: 1019, y: 587, w: 70.28, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Selection" },
    { x: 1159, y: 587, w: 112.9, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Confirmed only" },
    { x: 1019, y: 647, w: 55.81, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "History" },
    { x: 1159, y: 647, w: 64.39, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Included" },
    { x: 1025, y: 764.5, w: 115.64, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 700, color: '#ffffff', text: "Back to reports" },
    { x: 100, y: 789, w: 396.48, h: 19.84, font: 'IBM Plex Mono', size: 16, weight: 500, color: '#202722', text: "Officer signature   _____________________" },
    { x: 64, y: 934, w: 676.4, h: 17.36, font: 'Hanken Grotesk', size: 14, weight: 400, color: '#50605a', text: "Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement." },
    { x: 933, y: 925, w: 299.21, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#202722', slot: "titleBlock" },
    { x: 933, y: 948, w: 311.57, h: 16.12, font: 'Hanken Grotesk', size: 13, weight: 500, color: '#50605a', text: "Drawn by Roadster   ·   Checked by officer  __________" },
  ],
};

export const WORKBOOK_LAYOUT: LayoutScreen = {
  height: 980,
  shapes: [
    ["#ffffff", "M82 322L941 322C950.94 322 959 330.06 959 340L959 844C959 853.94 950.94 862 941 862L82 862C72.06 862 64 853.94 64 844L64 340C64 330.06 72.06 322 82 322"],
    ["#bdccc6", "M82 322L82 323L941 323L941 322L941 321L82 321L82 322M959 340L958 340L958 844L959 844L960 844L960 340L959 340M941 862L941 861L82 861L82 862L82 863L941 863L941 862M64 844L65 844L65 340L64 340L63 340L63 844L64 844M82 862L82 861C72.61 861 65 853.39 65 844L64 844L63 844C63 854.49 71.51 863 82 863L82 862M959 844L958 844C958 853.39 950.39 861 941 861L941 862L941 863C951.49 863 960 854.49 960 844L959 844M941 322L941 323C950.39 323 958 330.61 958 340L959 340L960 340C960 329.51 951.49 321 941 321L941 322M82 322L82 321C71.51 321 63 329.51 63 340L64 340L65 340C65 330.61 72.61 323 82 323L82 322"],
    ["#eef2ed", "M88 417L928 417L928 455L88 455L88 417"],
    ["#bdccc6", "M88 520L928 520L928 521L88 521L88 520"],
    ["#bdccc6", "M88 585L928 585L928 586L88 586L88 585"],
    ["#bdccc6", "M88 650L928 650L928 651L88 651L88 650"],
    ["#bdccc6", "M88 715L928 715L928 716L88 716L88 715"],
    ["#dceeff", "M1003 322L1358 322C1367.94 322 1376 330.06 1376 340L1376 844C1376 853.94 1367.94 862 1358 862L1003 862C993.06 862 985 853.94 985 844L985 340C985 330.06 993.06 322 1003 322"],
    ["#bdccc6", "M1003 322L1003 323L1358 323L1358 322L1358 321L1003 321L1003 322M1376 340L1375 340L1375 844L1376 844L1377 844L1377 340L1376 340M1358 862L1358 861L1003 861L1003 862L1003 863L1358 863L1358 862M985 844L986 844L986 340L985 340L984 340L984 844L985 844M1003 862L1003 861C993.61 861 986 853.39 986 844L985 844L984 844C984 854.49 992.51 863 1003 863L1003 862M1376 844L1375 844C1375 853.39 1367.39 861 1358 861L1358 862L1358 863C1368.49 863 1377 854.49 1377 844L1376 844M1358 322L1358 323C1367.39 323 1375 330.61 1375 340L1376 340L1377 340C1377 329.51 1368.49 321 1358 321L1358 322M1003 322L1003 321C992.51 321 984 329.51 984 340L985 340L986 340C986 330.61 993.61 323 1003 323L1003 322"],
    ["#eef2ed", "M1007 409L1352 409L1352 447L1007 447L1007 409"],
    ["#bdccc6", "M1007 507L1352 507L1352 508L1007 508L1007 507"],
    ["#bdccc6", "M1007 567L1352 567L1352 568L1007 568L1007 567"],
    ["#bdccc6", "M1007 627L1352 627L1352 628L1007 628L1007 627"],
    ["#bdccc6", "M1007 687L1352 687L1352 688L1007 688L1007 687"],
    ["#202722", "M1029 754L1134 754C1145.6 754 1155 763.4 1155 775C1155 786.6 1145.6 796 1134 796L1029 796C1017.4 796 1008 786.6 1008 775C1008 763.4 1017.4 754 1029 754"],
    ["#202722", "M1029 754L1029 755L1134 755L1134 754L1134 753L1029 753L1029 754M1134 796L1134 795L1029 795L1029 796L1029 797L1134 797L1134 796M1029 796L1029 795C1017.95 795 1009 786.05 1009 775L1008 775L1007 775C1007 787.15 1016.85 797 1029 797L1029 796M1155 775L1154 775C1154 786.05 1145.05 795 1134 795L1134 796L1134 797C1146.15 797 1156 787.15 1156 775L1155 775M1134 754L1134 755C1145.05 755 1154 763.95 1154 775L1155 775L1156 775C1156 762.85 1146.15 753 1134 753L1134 754M1029 754L1029 753C1016.85 753 1007 762.85 1007 775L1008 775L1009 775C1009 763.95 1017.95 755 1029 755L1029 754"],
    ["#bdccc6", "M64 911L1376 911L1376 912L64 912L64 911"],
  ],
  texts: [
    { x: 64, y: 156, w: 221.32, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "REPORTS   /   EXPORT PREVIEW" },
    { x: 62, y: 181, w: 466.79, h: 66.96, font: 'Lilita One', size: 54, weight: 400, color: '#202722', text: "Workbook preview" },
    { x: 65, y: 257, w: 531.44, h: 24.8, font: 'Hanken Grotesk', size: 20, weight: 400, color: '#50605a', slot: "fileLine" },
    { x: 90, y: 346, w: 236.68, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', text: "Observation register" },
    { x: 100, y: 427, w: 18.6, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "ID" },
    { x: 253, y: 427, w: 42, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "FAMILY" },
    { x: 368, y: 427, w: 65.4, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "SEVERITY" },
    { x: 495, y: 427, w: 65.4, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "DECISION" },
    { x: 651, y: 427, w: 65.4, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "EVIDENCE" },
    { x: 1011, y: 346, w: 161.5, h: 31, font: 'Happy Monkey', size: 25, weight: 400, color: '#202722', text: "Export details" },
    { x: 1019, y: 419, w: 42, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "FIELD" },
    { x: 1159, y: 419, w: 42, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#50605a', text: "VALUE" },
    { x: 1019, y: 467, w: 62.99, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Revision" },
    { x: 1159, y: 467, w: 20.92, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', slot: "revision" },
    { x: 1019, y: 527, w: 85.19, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Workspace" },
    { x: 1159, y: 527, w: 64.08, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', slot: "code" },
    { x: 1019, y: 587, w: 70.28, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Selection" },
    { x: 1159, y: 587, w: 112.9, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Confirmed only" },
    { x: 1019, y: 647, w: 55.81, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "History" },
    { x: 1159, y: 647, w: 64.39, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 400, color: '#202722', text: "Included" },
    { x: 89, y: 782, w: 524.7, h: 18.6, font: 'IBM Plex Mono', size: 15, weight: 500, color: '#202722', text: "WORKSHEETS    Register   /   Evidence   /   Review history" },
    { x: 1025, y: 764.5, w: 115.64, h: 19.84, font: 'Hanken Grotesk', size: 16, weight: 700, color: '#ffffff', text: "Back to reports" },
    { x: 64, y: 934, w: 676.4, h: 17.36, font: 'Hanken Grotesk', size: 14, weight: 400, color: '#50605a', text: "Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement." },
    { x: 933, y: 925, w: 299.21, h: 16.12, font: 'IBM Plex Mono', size: 13, weight: 500, color: '#202722', slot: "titleBlock" },
    { x: 933, y: 948, w: 311.57, h: 16.12, font: 'Hanken Grotesk', size: 13, weight: 500, color: '#50605a', text: "Drawn by Roadster   ·   Checked by officer  __________" },
  ],
};
