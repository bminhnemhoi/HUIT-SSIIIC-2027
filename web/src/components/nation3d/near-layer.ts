/**
 * Lớp nhìn gần cho cả nước: quanh chỗ đang xem thì thay khối nhà bằng nhà dựng theo khuôn và mẫu Blender, thêm đường, cầu,
 * cây, cột điện, mặt đất có hạt. Dữ liệu lấy theo ô z14, dựng theo ô nhỏ z18 (khoảng 145 m). Vùng chi tiết chỉ nới ra tới
 * nơi mọi ô nhỏ đã dựng xong và nới từ từ, nên cảnh hiện dần chứ không bật lên từng mảng.
 * Ngoài Đông Hòa không có độ sâu ngập, nên mọi biến về nước lũ trong shader dùng chung đều đặt bằng 0.
 */
import { VectorTile } from "@mapbox/vector-tile";
import { PbfReader } from "pbf";
import type { PMTiles } from "pmtiles";
import {
  BufferAttribute,
  BufferGeometry,
  Camera,
  Color,
  CustomBlending,
  DataTexture,
  DepthTexture,
  DoubleSide,
  DynamicDrawUsage,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  Matrix4,
  Mesh,
  NearestFilter,
  OneFactor,
  OneMinusSrcAlphaFactor,
  OrthographicCamera,
  RepeatWrapping,
  Scene,
  ShaderMaterial,
  SrcAlphaFactor,
  UnsignedIntType,
  Vector3,
  Vector2,
  Vector4,
  WebGLRenderTarget,
  ZeroFactor,
  type IUniform,
  type WebGLRenderer,
} from "three";
import { FLORA_FRAG, FLORA_VERT, GROUND_FRAG, GROUND_VERT, KIT_FRAG, KIT_VERT, NEAR, ROAD_FRAG, ROAD_VERT, SHADOW_PASS_FRAG, SOLID_FRAG, SOLID_VERT } from "@/components/province3d/detail-shaders";
import { poleTemplate } from "@/components/province3d/flora";
import { KIT, KIT_COUNT, MODEL_COUNT, applyKit, kitTemplates, modelFor, parseModels } from "@/components/province3d/kit";
import { createMaterials } from "@/components/province3d/materials";
import { parseSolids } from "@/components/province3d/mover";
import { DEPTH_TONE, SKY, SUN } from "@/components/province3d/palette";
import { HALF_WIDTH, resample, roadSteps, roomBeside } from "@/components/province3d/roads";
import { createRoofImagery } from "@/components/province3d/roof-imagery";
import { TREE_CAST_FRAG, TREE_FRAG, TREE_VERT } from "@/components/province3d/trees-shader";
import { FLOOD_GLSL, createFloodMask, type FloodShape } from "./flood-mask";
import { FRESH_NEAR_GLSL, PATCH_LENGTH, fillFresh, freshPath, patchCorner, patchTone, toneGrid, toneSpot, type ToneGrid } from "./fresh-water";
import { LEAF_FAR_GLSL, LEAF_TINT, LAND, PX, SUB, canopy, lookOf, netOf, palmShare, roadRank, softEdge, sprouts, surfaceAt, thinRank, treeShape, type HouseLook, type RoadLine } from "./near-tiles";
import { measureFooting } from "./footing";
import { standOn, GROUND_GLSL, type GroundMap } from "./ground-map";
import { depthRangeOf, knowUnpack } from "./no-stall";
import { primer } from "./primer";
import { calmRoof } from "./roof-tone";
import { LANDMARK_FRAG, LANDMARK_SHADOW_VERT, LANDMARK_VERT, SHADOW_FRAG } from "./shaders";
import { ROCK_FRAG, ROCK_KINDS, ROCK_M, ROCK_VERT, applyRock, parseRocks, rockSpots } from "./rocks";
import { SLOPE_GLSL, createSlopeLayer } from "./slope-layer";
import { TONE_GLSL, createToneMap } from "./tone-map";
import { DEM_Z, EARTH_M, HOUSE_Z, type HouseTile } from "./tiles";
import { createTowers } from "./towers";

const N = 2 ** HOUSE_Z;
/** Số điểm độ cao trên một cạnh ô nhỏ. */
const GRID = 8;
/** Tổng số nhà dựng chi tiết: đông hơn thì vùng chi tiết tự hẹp lại (phố cổ), thưa thì rộng ra (đồng quê). */
const HOUSE_BUDGET = 16000;
const MAX_TREES = 170000;
const MAX_POLES = 4000;
const MAX_NEAR_POLES = 300;
const MAX_SPANS = 3000;
/** Mỗi mẫu đá nhiều nhất từng này bản. */
const MAX_ROCKS = 1000;
const MAX_CELLS = 960;
const MAX_MODELS = 420;
const MODEL_M = 240;
const BLOCK_M = 1100;
const THIN_M = 900;
const FAR_M = 5400;
const NEAR_MAX_M = 2200;
const SHADOW_MAX_M = 1700;
const SHADOW_PX = 4096;
const TOP_PX = 2048;
/** Thời gian dựng ô trong một khung hình (ms). */
const BUILD_MS = 5;
/** Dựng đường, đọc mặt nước của ô mới: mỗi lượt chừng này (ms) rồi nhường cho khung hình. */
const SLICE_MS = 3;
const KEEP_TILES = 20;
/** Từ mức phóng này mới có tấm độ cao để vẽ sườn núi. */
const SLOPE_ZOOM = 11.5;
/** Đi xa gốc hơn mức này (m) thì dời gốc và dựng lại, để số thực 32 bit còn chính xác. */
const REBASE_M = 40000;
const POLE_M = 7.1;
const SOLID = { rails: 1, piers: 2, poles: 4 } as const;
/** Tấm bề mặt cuộn 4 × 4 ô z14, mỗi ô 512 điểm (khoảng 4,6 m) để bờ sông hồ đi đúng đường thật. */
const SURF = 4;
const MASK = 512;

type Point = { x: number; y: number };
type Tile = {
  x: number;
  y: number;
  state: "loading" | "ready" | "failed";
  retryAt: number;
  h: HouseTile | null;
  surf: Uint8ClampedArray | null;
  /** Sông, hồ, biển theo đa giác thật, 512 × 512, 0–255. */
  wet: Uint8Array | null;
  /** Phần nước được kéo về màu của vùng (fresh-water.ts), cùng cỡ với `wet`. */
  fresh: Uint8Array | null;
  /** Ô 10 m là nước thật chứ không phải nhiễu, 256 × 256, mép đã làm mềm. */
  pond: Uint8Array | null;
  /** Theo ô nhỏ: thứ tự nhà; điểm đường (x, y, nửa bề rộng, hướng); cột điện (x, y, hướng). */
  houses: number[][];
  roads: number[][];
  poles: number[][];
  rails: Float32Array;
  piers: Float32Array;
  meshes: Mesh[];
  casts: Mesh[];
};
/** 18 số mỗi nhà, xem `FIELD`; cây và cột 8 số mỗi cái. */
type Built = { n: number; at: Float32Array; looks: HouseLook[]; trees: Float32Array; poles: Float32Array; rocks: Float32Array; ground: Float32Array };

const swap = (src: string, from: string, to: string) => {
  if (!src.includes(from)) throw new Error(`shader đổi, không còn đoạn: ${from.slice(0, 40)}`);
  return src.replace(from, to);
};
/** Cách mắt từng này (m) thì mặt đất tự vẽ bắt đầu nhường, rồi nhường hẳn cho ảnh vệ tinh. */
const MELT_M = [700, 2600] as const;
/** Nước: màu sâu theo ảnh, gợn nhỏ, phản chiếu trời mạnh dần khi nhìn xiên, vệt nắng; mép nông ngả màu bùn. */
const WATER_GLSL = `// Ao chỉ có trong lưới 10 m: ảnh phải tối như nước thì mới vẽ nước, ruộng khô hay bãi cát thì vẫn là đất.
  float pond = smoothstep(0.42, 0.58, land.b) * smoothstep(0.40, 0.28, L) * (1.0 - smoothstep(0.3, 0.7, land.r));
  float wet = max(max(smoothstep(0.42, 0.58, land.r), pond), flood);
  if (wet > 0.001) {
    vec2 w1 = q * 0.21 + vec2(uClock * 0.11, uClock * 0.05), w2 = q * 0.63 - vec2(uClock * 0.09, -uClock * 0.16);
    float calm = clamp(1.3 - px / 1.6, 0.12, 1.0);
    vec2 slope = vec2(vnoise(w1) - vnoise(w1 + vec2(0.6, 0.0)) + (vnoise(w2) - vnoise(w2 + vec2(0.6, 0.0))) * 0.7, vnoise(w1) - vnoise(w1 + vec2(0.0, 0.6)) + (vnoise(w2) - vnoise(w2 + vec2(0.0, 0.6))) * 0.7);
    vec3 wn = normalize(vec3(slope * 0.16 * calm, 1.0));
    vec3 v = normalize(uEye - vWorld);
    float fres = 0.03 + 0.75 * pow(1.0 - max(dot(wn, v), 0.0), 4.0);
    vec3 r = reflect(-v, wn);
    vec3 sky = mix(vec3(0.86, 0.87, 0.85), vec3(0.42, 0.57, 0.74), clamp(r.z * 1.2, 0.0, 1.0));
    vec3 deep = mix(vec3(L) * vec3(0.92, 1.0, 0.98), ph, 0.75) * 0.82 + vec3(0.02, 0.035, 0.04);
    // Sông, hồ lớn lấy màu nước của vùng như ô nước phủ địa hình; ảnh chụp chỉ còn góp sáng tối nhẹ.
    if (uFreshAt.z > 0.0) deep = mix(deep, mix(freshTone(mix(freshNear(vWorld.xy, 0), freshNear(vWorld.xy, 1), lakeShare(land.a)), vnoise(q / 620.0), vnoise(q / 90.0)), ph, 0.1), freshCover(land.a));
    if (pond > 0.0) deep = mix(deep, uFreshAt.z > 0.0 ? freshTone(freshNear(vWorld.xy, 1), vnoise(q / 620.0), vnoise(q / 90.0)) : vec3(0.17, 0.23, 0.18), 0.7 * pond);
    // Nước lũ đục phù sa, còn lờ mờ thấy bờ ruộng, sân bên dưới.
    deep = mix(deep, vec3(0.375, 0.290, 0.178) * (0.82 + 0.3 * vnoise(q / 140.0)) + (vec3(L) - 0.25) * 0.16, flood * 0.92);
    vec3 water = mix(deep * (0.72 + 0.28 * shade(vWorld + vec3(0.0, 0.0, 0.2))), sky, fres);
    water += vec3(1.0, 0.93, 0.8) * pow(max(dot(r, uSun), 0.0), 220.0) * 0.5 * calm;
    water = mix(water * vec3(1.05, 0.96, 0.82), water, smoothstep(0.5, 0.95, max(max(land.r, land.b * pond), flood)));
    lit = mix(lit, water, wet);
    // Vệt sáng xanh nhạt đúng mép ngập: nước nâu cạnh đất nâu vẫn nhận ra ngay.
    lit = mix(lit, vec3(0.71, 0.89, 0.92), 4.0 * flood * (1.0 - flood) * 0.75);
  }
  // Càng xa càng trả lại màu ảnh vệ tinh, chỉ giữ bóng đổ, nên không lộ vòng ranh của vùng nhìn gần.
  float own = smoothstep(${MELT_M[1]}.0, ${MELT_M[0]}.0, length(uEye - vWorld));
  float dim = mix(0.76, 1.0, sun) * mix(0.86, 1.0, open);
  float cover = 1.0 - dim * (1.0 - own);
  gl_FragColor = vec4(haze(lit, vWorld) * own / max(cover, 0.001), alpha * cover);`;

/** Mặt đất: sông hồ có gợn và phản chiếu trời, ruộng có luống. */
const LAND_FRAG = swap(
  swap(swap(swap(GROUND_FRAG, "vec3 lit = sunlit(col, n, shade(vWorld + vec3(0.0, 0.0, 0.1)), skylight(vWorld + vec3(0.0, 0.0, 0.2)));", "float sun = shade(vWorld + vec3(0.0, 0.0, 0.1)), open = skylight(vWorld + vec3(0.0, 0.0, 0.2));\n  vec3 lit = sunlit(col, n, sun, open);"), "gl_FragColor = vec4(haze(lit, vWorld), alpha);", WATER_GLSL), "void main() {", `uniform sampler2D uSurf;\nuniform vec3 uSurfAt;\nuniform float uClock;\n${FRESH_NEAR_GLSL}\n${FLOOD_GLSL}\nvoid main() {\n  float flood = floodAt(vWorld.xy);\n  vec4 land = texture2D(uSurf, vec2(uSurfAt.x + vWorld.x * uSurfAt.z, uSurfAt.y - vWorld.y * uSurfAt.z));`),
  "float bump = ",
  `// Khán đài, sân tennis sơn xanh: ảnh ngả lam mà dữ liệu không ghi là nước thì vẽ thành nền sơn, để nguyên màu ảnh trông như vũng nước.
  float painted = blue * smoothstep(0.05, 0.10, L) * (1.0 - max(land.r, land.b));
  col = mix(col, yard * mix(vec3(1.0), ph / max(L, 0.05), 0.4 * smoothstep(0.18, 0.34, L)), painted);
  vec2 plot = floor(mat2(0.94, 0.34, -0.34, 0.94) * q / vec2(46.0, 27.0));
  float dir = floor(hash(plot) * 2.0) * 1.5708 + 0.35;
  float row = sin(dot(q, vec2(cos(dir), sin(dir))) * 7.4 + (mid - 0.5) * 1.5) * clamp(1.4 - px / 0.3, 0.0, 1.0);
  vec3 rice = mix(vec3(0.27, 0.36, 0.12), vec3(0.52, 0.55, 0.23), smoothstep(0.10, 0.44, L)) * mix(vec3(1.0), tLeafy, 0.9) * (1.0 + 0.17 * row);
  col = mix(col, rice, smoothstep(0.35, 0.75, land.g) * veg * 0.6);
  float bump = `,
);
/** Tán lá quanh ta luôn nhận ánh trời từ mọi phía: rừng rậm không được tối đen khi nhìn ngược nắng. */
const LEAF_FRAG = swap(swap(swap(swap(swap(TREE_FRAG, "flat varying vec3 vKind;", "flat varying vec3 vKind;\nflat varying vec3 vTone;"), ...LEAF_TINT), "  gl_FragColor = vec4(haze(lit, vWorld), clamp(a", `${LEAF_FAR_GLSL}  gl_FragColor = vec4(haze(lit, vWorld), clamp(a`), "  // Nắng xuyên lá", "  lit += col * vec3(0.92, 1.0, 0.78) * leaf * 0.72;\n  // Nắng xuyên lá"), "float sh = shade(p + n * 0.3);", "float sh = mix(0.55, 1.0, shade(p + n * 0.3));");
/** Đường hiện dần cùng vùng nhìn gần; ngoài vùng đó ảnh vệ tinh đã có đường. */
const NEAR_ROAD_FRAG = swap(swap(swap(ROAD_FRAG, "uniform float uSolid;", `${NEAR}\n${FLOOD_GLSL}\nuniform float uSolid;`), "  gl_FragColor = vec4(haze(lit, vWorld), a);", "  // Đường trong vùng ngập chìm dưới nước, chỉ còn vệt mờ; mặt cầu thì vẫn khô.\n  if (uSolid < 0.5) a *= 1.0 - 0.8 * floodAt(vWorld.xy);\n  gl_FragColor = vec4(haze(lit, vWorld), a);"), "if (a < 0.01) discard;", "float close = nearness(vWorld.xy);\n  a = uSolid > 0.5 ? step(0.05, close) : a * close;\n  if (a < 0.01) discard;");

/** Mọi vật đứng trên mặt đất đang vẽ. Lan can, trụ và mặt cầu thì không: cầu giữ độ cao của chính nó. */
const KIT_ON = swap(standOn(KIT_VERT, "aPos", "vec3"), "  vInfo = vec4(aPart, d,", "  // Móng kéo xuống tới đất ở phía thấp của sườn, nên nhà trên dốc không hở chân.\n  if (l.z < -0.05 && aPart < 7.5) vWorld.z = min(vWorld.z, groundAt(vWorld.xy, vWorld.z) - 0.3);\n  vInfo = vec4(aPart, d,");
const FLORA_ON = standOn(FLORA_VERT, "aAt", "vec4");
const TREE_ON = swap(swap(standOn(TREE_VERT, "aAt", "vec4"), "uniform float uLift;", `${TONE_GLSL}\nflat varying vec3 vTone;\nuniform vec3 uSun;\nuniform float uLift;`), "  int k = int(", "  vTone = leafTone(aAtOn.xy, aAtOn.z);\n  vec2 toSun = normalize(uSun.xy) * 22.0;\n  vTone *= reliefOf((groundAt(aAtOn.xy + toSun, aAtOn.z) - groundAt(aAtOn.xy - toSun, aAtOn.z)) / 44.0);\n  int k = int(");
const POLE_ON = standOn(SOLID_VERT, "aAt", "vec4");
const lay = (src: string, lift: string) => swap(swap(src, "void main() {", `${GROUND_GLSL}\nvoid main() {`), "vWorld = position + vec3(0.0, 0.0, uLift);", `vWorld = vec3(position.xy, groundAt(position.xy, position.z) + ${lift}uLift);`);
const GROUND_ON = lay(GROUND_VERT, "");
/** Chỗ dốc và ruộng bậc thang nhường cho lớp sườn núi vẽ bên dưới; sân xi măng chỉ có ở khu xây dựng, chỗ khác là đất đá. */
const LAND_ON = swap(
  swap(
    // Mây, bóng mây trên ảnh không phải màu đất.
    swap(swap(LAND_FRAG, "  vec3 ph = mix(w.rgb, k.rgb, k.a);", "  vec3 ph = mix(mix(w.rgb, k.rgb, k.a), leafTone(vWorld.xy, vWorld.z), max(lostPhoto(toneHere, landHere), blueCast(toneHere, landHere)) * (1.0 - max(landHere.r, max(landHere.g, landHere.a))));"), "uniform sampler2D uSurf;", `${SLOPE_GLSL}\nuniform sampler2D uSurf;`),
    "  if (alpha < 0.004) discard;",
    `  vec4 toneHere = texture2D(uTone, toneUv(vWorld.xy)), landHere = texture2D(uLand, toneUv(vWorld.xy));
  float upHere = slopeNormal(vWorld.xy, vWorld.z, 12.0).z;
  alpha *= 1.0 - max(slopeCover(upHere, toneHere, landHere), terraceAt(landHere, upHere, vWorld.z)) * toneOn(vWorld.xy) * (1.0 - flood);
  if (alpha < 0.004) discard;`,
  ),
  "  // Cỏ thật ngả ô liu",
  `  float town = smoothstep(0.02, 0.25, landHere.g);
  yard = mix(mix(vec3(0.40, 0.35, 0.27), ph, 0.35) * mix(vec3(1.0), tDirt, 1.1) * (1.0 + (mid - 0.5) * 0.3 * fm), yard, town);
  // Cỏ thật ngả ô liu`,
);
/** Điểm đường cách nhau 10 m nên giữa hai điểm có thể chìm dưới sống đất: kéo về phía mắt theo khoảng cách. Chỉ đổi độ sâu, không đổi chỗ trên màn hình. */
const ROAD_ON = swap(lay(ROAD_VERT, "0.12 + "), "normalize(uEye - vWorld) * 0.35", "normalize(uEye - vWorld) * (0.35 + 0.005 * length(uEye - vWorld))");

export type NearSource = {
  roads: PMTiles;
  water: PMTiles;
  surface: PMTiles;
  houses: (x: number, y: number) => Promise<HouseTile | null>;
  dem: (x: number, y: number) => Promise<Uint8ClampedArray | null>;
  /** Ô mặt đất z14 (loại đất, cây), có dấu dải cây sau bãi cát. */
  ground: (x: number, y: number) => Promise<Uint8ClampedArray | null>;
  pixels: (b: Blob) => Promise<Uint8ClampedArray>;
};

export function createNearLayer(src: NearSource, imageryUrl: ((z: number, x: number, y: number) => string) | undefined, ground: GroundMap, repaint: () => void) {
  // Hệ mét cục bộ: gốc theo Mercator 0–1; mọi ô z14 có cùng cạnh trong hệ này.
  const origin = { x: 0, y: 0 };
  let unit = 1;
  let side = 1;
  let cell = 1;
  let lat0 = 0;
  let placed = false;
  let steep = false;
  const tiles = new Map<string, Tile>();
  const heights = new Map<string, Uint8ClampedArray>();
  const built = new Map<number, Built>();
  const abort = new AbortController();
  let epoch = 0;

  const u: Record<string, IUniform> = {
    uEye: { value: new Vector3() },
    uSun: { value: new Vector3(...SUN).normalize() },
    uFog: { value: new Color().setStyle(SKY.fog, "srgb-linear") },
    uFogFar: { value: 30000 },
    uTime: { value: 0 },
    uRise: { value: 0 },
    uFlood: { value: 0 },
    uGrow: { value: 1 },
    uSelected: { value: -1 },
    uGauge: { value: new Vector3() },
    uClock: { value: 0 },
    uLift: { value: 0.35 },
    uBox: { value: new Vector4() },
    uShallow: { value: new Color().setStyle(DEPTH_TONE.shallow, "srgb-linear") },
    uMid: { value: new Color().setStyle(DEPTH_TONE.mid, "srgb-linear") },
    uDeep: { value: new Color().setStyle(DEPTH_TONE.deep, "srgb-linear") },
  };
  const dry = new DataTexture(new Uint8Array(4), 1, 1);
  dry.needsUpdate = true;
  u.uDepth = { value: dry };
  const tone = createToneMap(imageryUrl, src.surface, src.pixels, repaint);
  /** Gốc của tấm màu trong hệ của lớp này, và trong hệ chạy theo tâm nhìn (cây xa). */
  const [toneNear, toneFar] = [{ value: new Vector4() }, { value: new Vector4() }];
  Object.assign(u, ground.maps, ground.at(), tone.uniforms, { uToneAt: toneNear });

  const surfTex = new DataTexture(new Uint8Array((SURF * MASK) ** 2 * 4), SURF * MASK, SURF * MASK);
  surfTex.wrapS = surfTex.wrapT = RepeatWrapping;
  surfTex.magFilter = surfTex.minFilter = LinearFilter;
  surfTex.needsUpdate = true;
  const surfOwner = new Array<string>(SURF * SURF).fill("");
  // Chỉ chép mảnh vừa đổi lên card: chép lại nguyên tấm là 16 MB mỗi khi có ô mới.
  const surfPiece = new DataTexture(new Uint8Array(MASK * MASK * 4), MASK, MASK);
  const surfWaiting: { data: Uint8Array; at: Vector2 }[] = [];
  const surfAt = new Vector3();
  /** Màu nước theo vùng quanh chỗ nhìn; `freshAt` bằng 0 khi chưa tải xong, lúc đó sông giữ màu ảnh. */
  const fresh = new Float32Array(PATCH_LENGTH);
  const freshAt = new Vector4();
  let tones: ToneGrid | null = null;
  const placeFresh = (c: Point) => {
    if (!tones) return;
    const corner = patchCorner(tones, c);
    patchTone(tones, corner, fresh);
    const [u0, v0, du, dv] = toneSpot(origin.x, origin.y, unit);
    freshAt.set(u0 * tones.width - 0.5 - corner[0], v0 * tones.height - 0.5 - corner[1], du * tones.width, dv * tones.height);
  };
  void toneGrid().then((g) => {
    tones = g;
    repaint();
  });

  const flood = createFloodMask();
  const materials = createMaterials(repaint);
  let roofs = createRoofImagery(() => "", origin, 1, false);
  const roofUniforms: Record<string, IUniform> = Object.fromEntries(["uRoofNearMap", "uRoofNearMask", "uRoofNear", "uRoofNearAt", "uRoofWideMap", "uRoofWideMask", "uRoofWide", "uRoofWideAt"].map((k) => [k, { value: null }]));
  const bindRoofs = () => {
    roofs.levels.forEach((l, i) => {
      const name = i ? "uRoofWide" : "uRoofNear";
      roofUniforms[`${name}Map`].value = l.color;
      roofUniforms[`${name}Mask`].value = l.mask;
      roofUniforms[name].value = l.place;
      roofUniforms[`${name}At`].value = l.center;
    });
  };
  bindRoofs();

  // ---- Dữ liệu theo ô ----
  /** Tấm độ cao vừa đọc: các điểm liền nhau gần như luôn chung một tấm. */
  const last = { x: NaN, y: NaN, d: null as Uint8ClampedArray | null };
  const sheet = (x: number, y: number) => {
    if (last.d && last.x === x && last.y === y) return last.d;
    const d = heights.get(`${x}/${y}`);
    if (d) Object.assign(last, { x, y, d });
    return d;
  };
  /** Độ cao tại vị trí tính theo ô z14 (số thực), nối liền qua mép ô. */
  const heightAt = (gx: number, gy: number) => {
    const k = 256 / 2 ** (HOUSE_Z - DEM_Z);
    // Số đo nằm ở tâm điểm ảnh, xem demAt.
    const [px, py] = [gx * k - 0.5, gy * k - 0.5];
    const [i, j] = [Math.floor(px), Math.floor(py)];
    const read = (a: number, b: number): number => {
      let d = sheet(a >> 8, b >> 8);
      if (!d) {
        // Thiếu ô bên cạnh thì dùng điểm sát mép của ô chứa vị trí này.
        const [tx, ty] = [Math.floor(gx * k) >> 8, Math.floor(gy * k) >> 8];
        [a, b] = [Math.min(Math.max(a, tx << 8), (tx << 8) | 255), Math.min(Math.max(b, ty << 8), (ty << 8) | 255)];
        d = sheet(a >> 8, b >> 8);
        if (!d) return 0;
      }
      const q = ((b & 255) * 256 + (a & 255)) * 4;
      return d[q] * 256 + d[q + 1] + d[q + 2] / 256 - 32768;
    };
    const [fx, fy] = [px - i, py - j];
    return (read(i, j) * (1 - fx) + read(i + 1, j) * fx) * (1 - fy) + (read(i, j + 1) * (1 - fx) + read(i + 1, j + 1) * fx) * fy;
  };
  const gx = (x: number) => origin.x * N + x / side;
  const gy = (y: number) => origin.y * N - y / side;
  const zAt = (x: number, y: number) => heightAt(gx(x), gy(y));
  /** Cao độ đúng trên mặt tam giác của lưới đất đang vẽ, để đường không chìm dưới nếp gấp của lưới. */
  const meshAt = (x: number, y: number) => {
    const k = SUB * GRID;
    const [px, py] = [gx(x) * k, gy(y) * k];
    const [i, j] = [Math.floor(px), Math.floor(py)];
    const [fx, fy] = [px - i, py - j];
    const [b, d] = [heightAt((i + 1) / k, j / k), heightAt(i / k, (j + 1) / k)];
    if (fx + fy <= 1) {
      const a = heightAt(i / k, j / k);
      return a + (b - a) * fx + (d - a) * fy;
    }
    const e = heightAt((i + 1) / k, (j + 1) / k);
    return e + (d - e) * (1 - fx) + (b - e) * (1 - fy);
  };
  const slotOf = (x: number, y: number) => {
    const [cx, cy] = [Math.floor(gx(x) * SUB), Math.floor(gy(y) * SUB)];
    return { cx, cy };
  };
  const cellKey = (cx: number, cy: number) => cy * N * SUB + cx;
  const cellMid = (cx: number, cy: number): Point => ({ x: ((cx + 0.5) / SUB - origin.x * N) * side, y: (origin.y * N - (cy + 0.5) / SUB) * side });
  const inTile = (cx: number, cy: number) => (cy % SUB) * SUB + (cx % SUB);

  const readRoads = (buf: ArrayBuffer | undefined, t: Tile): RoadLine[] => {
    const layer = buf && new VectorTile(new PbfReader(new Uint8Array(buf))).layers.roads;
    if (!layer) return [];
    const out: RoadLine[] = [];
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i);
      const rank = roadRank(f.properties.class);
      if (rank < 0 || f.properties.tunnel) continue;
      for (const line of f.loadGeometry()) {
        const cut = (p: Point) => p.x < 0 || p.y < 0 || p.x > layer.extent || p.y > layer.extent;
        out.push({
          rank,
          bridge: f.properties.bridge === true,
          pts: line.map((p) => [(t.x + p.x / layer.extent - origin.x * N) * side, (origin.y * N - t.y - p.y / layer.extent) * side]),
          cutStart: cut(line[0]),
          cutEnd: cut(line[line.length - 1]),
        });
      }
    }
    return out;
  };

  const readWater = (buf: ArrayBuffer | undefined): { wet: Uint8Array; fresh: Uint8Array | null } | null => {
    const layer = buf && new VectorTile(new PbfReader(new Uint8Array(buf))).layers.water;
    if (!layer) return null;
    const g = new OffscreenCanvas(MASK, MASK).getContext("2d", { willReadFrequently: true })!;
    const k = MASK / layer.extent;
    g.fillStyle = "white";
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i);
      if (f.type !== 3) continue;
      g.beginPath();
      for (const line of f.loadGeometry()) line.forEach((p, j) => (j ? g.lineTo(p.x * k, p.y * k) : g.moveTo(p.x * k, p.y * k)));
      g.fill("evenodd");
    }
    const cover = () => {
      const px = g.getImageData(0, 0, MASK, MASK).data;
      const out = new Uint8Array(MASK * MASK);
      for (let i = 0; i < out.length; i++) out[i] = px[i * 4 + 3];
      return out;
    };
    const wet = cover();
    const path = freshPath(layer, HOUSE_Z);
    if (!path) return { wet, fresh: null };
    g.clearRect(0, 0, MASK, MASK);
    g.scale(MASK, MASK);
    fillFresh(g, path);
    return { wet, fresh: cover() };
  };

  /** Việc nặng của các ô xếp chung một hàng, làm từng lượt ngắn: nhiều ô tới cùng lúc cũng không làm khựng hình. */
  let line: Promise<unknown> = Promise.resolve();
  const inTurn = <T>(job: Generator<void, T>): Promise<T> => {
    const run = line.then(async () => {
      for (;;) {
        const begun = performance.now();
        do {
          const r = job.next();
          if (r.done) return r.value;
        } while (performance.now() - begun < SLICE_MS);
        await new Promise((ok) => setTimeout(ok));
      }
    });
    line = run.catch(() => {});
    return run;
  };

  const loadTile = async (t: Tile, born: number) => {
    const s = 2 ** (HOUSE_Z - DEM_Z);
    const [dx, dy] = [t.x >> 2, t.y >> 2];
    // Ô nằm sát mép ô độ cao thì cần cả ô kế bên, nếu không mặt đất hở một khe.
    const beside = (v: number) => (v % s === 0 ? [0, -1] : v % s === s - 1 ? [0, 1] : [0]);
    const need = beside(t.x).flatMap((i) => beside(t.y).map((j) => [dx + i, dy + j]));
    const [h, road, river, surf] = await Promise.all([
      src.houses(t.x, t.y),
      src.roads.getZxy(HOUSE_Z, t.x, t.y, abort.signal),
      src.water.getZxy(HOUSE_Z, t.x, t.y, abort.signal),
      // Chưa có tệp bề mặt thì vẫn dựng: cây lấy theo ảnh vệ tinh.
      src.ground(t.x, t.y).catch(() => null),
      ...need.map(([x, y]) => src.dem(x, y).then((d) => void (d && heights.set(`${x}/${y}`, d)))),
    ]);
    const stale = () => abort.signal.aborted || born !== epoch;
    if (stale()) return;
    t.h = h;
    t.surf = surf;
    await inTurn(raise(t, road?.data as ArrayBuffer | undefined, river?.data as ArrayBuffer | undefined, stale));
  };

  const raise = function* (t: Tile, road: ArrayBuffer | undefined, river: ArrayBuffer | undefined, stale: () => boolean): Generator<void, void> {
    if (stale()) return;
    const h = t.h;
    const water = readWater(river);
    [t.wet, t.fresh] = [water?.wet ?? null, water?.fresh ?? null];
    yield;
    if (t.surf) {
      t.pond = new Uint8Array(256 * 256);
      for (let r = 0; r < 256; r++) {
        for (let c = 0; c < 256; c++) t.pond[r * 256 + c] = pond(t.surf, c, r) ? 255 : 0;
        if (r % 8 === 7) yield;
      }
      if (t.pond.includes(255)) t.pond = softEdge(t.pond, 256);
      yield;
    }
    for (let i = 0; i < (h?.n ?? 0); i++) t.houses[Math.min(Math.floor(h!.y[i] * SUB), SUB - 1) * SUB + Math.min(Math.floor(h!.x[i] * SUB), SUB - 1)].push(i);
    const net = netOf(readRoads(road, t));
    yield;
    const put = (list: number[][], x: number, y: number, ...v: number[]) => {
      const { cx, cy } = slotOf(x, y);
      if (cx >> 4 === t.x && cy >> 4 === t.y) list[inTile(cx, cy)].push(x, y, ...v);
    };
    for (const e of net.edges) {
      const p = resample(e.pts, 10);
      p.forEach(([x, y], i) => {
        const q = p[Math.min(i + 1, p.length - 1)];
        const o = p[Math.max(i - 1, 0)];
        const a = Math.atan2(q[1] - o[1], q[0] - o[0]);
        put(t.roads, x, y, HALF_WIDTH[e.rank], a);
        if (!e.bridge && e.rank > 0 && e.rank < 4 && i % 4 === 2) {
          const off = HALF_WIDTH[e.rank] + 0.9;
          put(t.poles, x - Math.sin(a) * off, y + Math.cos(a) * off, a);
        }
      });
      yield;
    }
    const boxes: number[] = [];
    for (let i = 0; i < (h?.n ?? 0); i++) boxes.push(houseX(t, i), houseY(t, i), Math.cos(h!.angle[i]), Math.sin(h!.angle[i]), h!.length[i] / 2, h!.width[i] / 2);
    const r = yield* roadSteps(net, meshAt, roomBeside(boxes));
    // Gốc tọa độ đã dời trong lúc dựng: số liệu này theo gốc cũ, bỏ.
    if (stale()) return;
    t.rails = new Float32Array(r.rails);
    t.piers = new Float32Array(r.piers);
    for (const [g, mat, cast, order] of [[r.flat, roadMat, null, 0.5], [r.deck, deckMat, deckCast, 0]] as const) {
      const mesh = new Mesh(g, mat);
      mesh.frustumCulled = false;
      mesh.renderOrder = order;
      scene.add(mesh);
      t.meshes.push(mesh);
      if (cast) {
        const c = new Mesh(g, cast);
        c.frustumCulled = false;
        castScene.add(c);
        t.casts.push(c);
      }
    }
    t.state = "ready";
  };

  const dropTile = (key: string) => {
    const t = tiles.get(key);
    if (!t) return;
    for (const m of t.meshes) {
      scene.remove(m);
      m.geometry.dispose();
    }
    castScene.remove(...t.casts);
    tiles.delete(key);
    if (t.state !== "ready") return;
    for (let j = 0; j < SUB; j++) for (let i = 0; i < SUB; i++) built.delete(cellKey(t.x * SUB + i, t.y * SUB + j));
  };

  /** Ô 10 m bị xếp là nước mà quanh nó phần lớn là đất: nhiễu của ảnh vệ tinh, bỏ để mặt đất không thủng từng miếng mờ. */
  const pond = (s: Uint8ClampedArray, c: number, r: number) => {
    if (s[(r * 256 + c) * 4] !== LAND.water) return false;
    let n = 0;
    for (let j = Math.max(r - 3, 0); j <= Math.min(r + 3, 255); j++) for (let i = Math.max(c - 3, 0); i <= Math.min(c + 3, 255); i++) n += s[(j * 256 + i) * 4] === LAND.water ? 1 : 0;
    return n >= 26;
  };
  /** Chép vào tấm cuộn: R nước theo đa giác, G ruộng, B nước theo lưới 10 m, A nước tô theo màu của vùng. */
  const paintSurface = (key: string, t: Tile) => {
    const [i, j] = [t.x % SURF, t.y % SURF];
    if (surfOwner[j * SURF + i] === key) return;
    surfOwner[j * SURF + i] = key;
    const data = new Uint8Array(MASK * MASK * 4);
    for (let r = 0, o = 0; r < MASK; r++) {
      for (let c = 0; c < MASK; c++, o += 4) {
        const k = t.surf ? t.surf[((r >> 1) * 256 + (c >> 1)) * 4] : 0;
        data[o] = t.wet ? t.wet[r * MASK + c] : 0;
        data[o + 1] = k === LAND.field ? 255 : 0;
        data[o + 2] = t.pond ? t.pond[(r >> 1) * 256 + (c >> 1)] : 0;
        data[o + 3] = t.fresh ? t.fresh[r * MASK + c] : 0;
      }
    }
    surfWaiting.push({ data, at: new Vector2(i * MASK, j * MASK) });
  };

  // ---- Dựng một ô nhỏ ----
  const neighbours = (cx: number, cy: number) => {
    const out: { t: Tile; i: number }[] = [];
    for (let j = -1; j <= 1; j++)
      for (let i = -1; i <= 1; i++) {
        const t = tiles.get(`${(cx + i) >> 4}/${(cy + j) >> 4}`);
        if (!t || t.state === "loading") return null;
        if (t.state === "ready") out.push({ t, i: inTile(cx + i, cy + j) });
      }
    return out;
  };
  const houseX = (t: Tile, i: number) => (t.x + t.h!.x[i] - origin.x * N) * side;
  const houseY = (t: Tile, i: number) => (origin.y * N - t.y - t.h!.y[i]) * side;

  const buildCell = (cx: number, cy: number, around: { t: Tile; i: number }[]): Built => {
    const mid = cellMid(cx, cy);
    const me = around.find((n) => n.t.x === cx >> 4 && n.t.y === cy >> 4 && n.i === inTile(cx, cy));
    const roads = around.flatMap((n) => n.t.roads[n.i]);
    // Nhà chắn chỗ trồng cây, chỉ giữ căn có thể chạm vào ô này: x, y, cos, sin, nửa dài, nửa rộng.
    const walls: number[] = [];
    for (const { t, i } of around)
      for (const h of t.houses[i]) {
        const [x, y, l, w] = [houseX(t, h), houseY(t, h), t.h!.length[h] / 2, t.h!.width[h] / 2];
        if (Math.max(Math.abs(x - mid.x), Math.abs(y - mid.y)) < cell / 2 + l + w + 4) walls.push(x, y, Math.cos(t.h!.angle[h]), Math.sin(t.h!.angle[h]), l, w);
      }
    const isFree = (x: number, y: number, r: number) => {
      for (let i = 0; i < walls.length; i += 6) {
        const [dx, dy] = [x - walls[i], y - walls[i + 1]];
        if (Math.abs(dx * walls[i + 2] + dy * walls[i + 3]) < walls[i + 4] + r && Math.abs(dy * walls[i + 2] - dx * walls[i + 3]) < walls[i + 5] + r) return false;
      }
      for (let i = 0; i < roads.length; i += 4) {
        const [dx, dy] = [x - roads[i], y - roads[i + 1]];
        if (dx * dx + dy * dy > (roads[i + 2] + r + 6) ** 2) continue;
        if (Math.abs(dy * Math.cos(roads[i + 3]) - dx * Math.sin(roads[i + 3])) < roads[i + 2] + r * 0.8) return false;
      }
      return true;
    };

    const list = me ? me.t.houses[me.i] : [];
    const at = new Float32Array(list.length * 11);
    const looks: HouseLook[] = [];
    list.forEach((i, j) => {
      const h = me!.t.h!;
      const [x, y, seed] = [houseX(me!.t, i), houseY(me!.t, i), h.seed[i] / 255];
      const photo = roofs.colorAt(x, y, h.width[i] > 9 ? 1 : 0);
      const [r, g, b] = calmRoof(photo ? [photo.r, photo.g, photo.b] : [0, 0, 0]);
      const tone = photo && { r, g, b };
      let best = Infinity;
      let way = 0;
      for (let q = 0; q < roads.length; q += 4) {
        const [dx, dy] = [roads[q] - x, roads[q + 1] - y];
        const d = dx * dx + dy * dy;
        if (d < best) [best, way] = [d, Math.atan2(dy, dx)];
      }
      const look = lookOf({ length: h.length[i], width: h.width[i], height: h.height[i], measured: h.measured[i] === 1 }, tone, Math.max(Math.sqrt(best) - h.length[i] / 2, 0), seed);
      const c = tone ?? (seed < 0.5 ? { r: 0.62, g: 0.4, b: 0.32 } : { r: 0.6, g: 0.64, b: 0.67 });
      const rel = way - h.angle[i];
      const facing = look.kit === KIT.tube2 || look.kit === KIT.tube3 ? Math.cos(rel) > 0 : Math.sin(rel) < 0;
      at.set([x, y, zAt(x, y), h.length[i], h.width[i], h.angle[i] + (best < Infinity && !facing ? Math.PI : 0), c.r, c.g, c.b, seed, look.tall ? -1 : modelFor(look.kit, h.length[i], h.width[i], c)], j * 11);
      looks.push(look);
    });

    const trees: number[] = [];
    const poles: number[] = [];
    const lat = Math.atan(Math.sinh(Math.PI * (1 - (2 * (cy + 0.5)) / (N * SUB)))) * (180 / Math.PI);
    const gap = cell / PX;
    const [left, top] = [mid.x - cell / 2, mid.y + cell / 2];
    const surf = me?.t.surf ?? null;
    const [ox, oy] = [(cx % SUB) * PX, (cy % SUB) * PX];
    for (let r = 0; me && r < PX; r++)
      for (let c = 0; c < PX; c++) {
        let [land, cover, high, belt] = [0, 0, 0, false];
        const [mx, my] = [left + (c + 0.5) * gap, top - (r + 0.5) * gap];
        const photo = roofs.colorAt(mx, my, 0);
        const lum = photo ? photo.r * 0.3 + photo.g * 0.59 + photo.b * 0.11 : 0.2;
        if (surf) {
          ({ land, cover, height: high, belt } = surfaceAt(surf, ox + c, oy + r));
        } else if (photo) {
          const green = photo.g - Math.max(photo.r, photo.b);
          // Chưa có dữ liệu tán cây: chỉ đoán ở mảng xanh thẫm, vì ruộng lúa cũng xanh.
          if (green > 0.03 && lum < 0.15) [cover, high] = [0.35, 5.5];
        }
        const damp = me.t.wet?.[(((oy + r) * MASK) / 256) * MASK + ((ox + c) * MASK) / 256 + MASK + 1] ?? 0;
        if (land === LAND.water || damp > 100) continue;
        const { count, radius } = canopy(cover, high, gap * gap);
        sprouts(cx, cy, c, r, count, (t) => {
          const [x, y] = [left + (c + t.fx) * gap, top - (r + t.fy) * gap];
          if (!isFree(x, y, 0.8)) return;
          const z = zAt(x, y);
          const [kind, wide, h] = treeShape(t, high, radius, palmShare(lat, z, land, belt), belt);
          trees.push(x, y, z, kind, wide, h, t.size * 6.28, Math.min(0.25 + lum * 1.2, 0.8));
        });
      }
    if (me) for (let i = 0, p = me.t.poles[me.i]; i < p.length; i += 3) if (isFree(p[i], p[i + 1], 0.1)) poles.push(p[i], p[i + 1], zAt(p[i], p[i + 1]), 4.5, POLE_M, POLE_M, p[i + 2], 0);

    const ground = new Float32Array((GRID + 1) ** 2 * 3);
    for (let r = 0, k = 0; r <= GRID; r++)
      for (let c = 0; c <= GRID; c++, k += 3) ground.set([left + (c / GRID) * cell, top - (r / GRID) * cell, heightAt((cx + c / GRID) / SUB, (cy + r / GRID) / SUB)], k);
    return { n: list.length, at, looks, trees: new Float32Array(trees), poles: new Float32Array(poles), rocks: rockSpots(cx, cy, left, top, cell, zAt, isFree), ground };
  };

  // ---- Bóng đổ: nắng gần, nắng rộng, và nhìn thẳng từ trên xuống cho góc khuất ----
  const shadowTarget = (size: number) => {
    const t = new WebGLRenderTarget(size, size, { depthBuffer: true });
    t.depthTexture = new DepthTexture(size, size, UnsignedIntType);
    t.depthTexture.minFilter = t.depthTexture.magFilter = NearestFilter;
    return t;
  };
  const passes = [SHADOW_PX, SHADOW_PX, TOP_PX].map((s) => ({ target: shadowTarget(s), mat: new Matrix4() }));
  const [tight, wide, down] = passes;
  const shadowU: Record<string, IUniform> = {
    uShadowNear: { value: tight.target.depthTexture },
    uShadowNearMat: { value: tight.mat },
    uShadowMap: { value: wide.target.depthTexture },
    uShadowMat: { value: wide.mat },
    uTopMap: { value: down.target.depthTexture },
    uTopMat: { value: down.mat },
    uShadowOn: { value: 0 },
  };
  const near = new Vector3();
  const shared: Record<string, IUniform> = { ...u, ...shadowU, uNear: { value: near }, uFloodMap: { value: flood.map }, uFloodAt: { value: flood.place }, ...materials.uniforms };
  const castU: Record<string, IUniform> = { ...u, ...materials.uniforms, uShadowMat: { value: new Matrix4() }, uCastDir: { value: new Vector3() } };

  const scene = new Scene();
  const castScene = new Scene();
  const mats: ShaderMaterial[] = [];
  const mat = (v: string, f: string, extra: Record<string, IUniform> = {}) => {
    const m = new ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: { ...shared, ...extra }, side: DoubleSide });
    mats.push(m);
    return m;
  };
  const castMat = (v: string, f: string = SHADOW_PASS_FRAG) => {
    const m = new ShaderMaterial({ vertexShader: v, fragmentShader: f, uniforms: castU, side: DoubleSide, defines: { SHADOW_PASS: 1 } });
    mats.push(m);
    return m;
  };
  const [kitMat, kitCast] = [mat(KIT_ON, KIT_FRAG), castMat(KIT_ON)];
  const [floraMat, floraCast] = [mat(FLORA_ON, FLORA_FRAG), castMat(FLORA_ON)];
  const [solidMat, solidCast] = [mat(SOLID_VERT, SOLID_FRAG), castMat(SOLID_VERT)];
  const [poleMat, poleCast] = [mat(POLE_ON, SOLID_FRAG), castMat(POLE_ON)];
  const [treeMat, treeCast] = [mat(TREE_ON, LEAF_FRAG), castMat(TREE_ON, TREE_CAST_FRAG)];
  treeMat.alphaToCoverage = true;
  Object.assign(treeMat, { blending: CustomBlending, blendSrc: OneFactor, blendDst: ZeroFactor, blendSrcAlpha: ZeroFactor, blendDstAlpha: OneFactor });
  const groundMat = mat(GROUND_ON, LAND_ON, { ...roofUniforms, uSurf: { value: surfTex }, uSurfAt: { value: surfAt }, uFresh: { value: fresh }, uFreshAt: { value: freshAt } });
  Object.assign(groundMat, { blending: CustomBlending, blendSrc: SrcAlphaFactor, blendDst: OneMinusSrcAlphaFactor });
  const [deckMat, deckCast] = [mat(ROAD_VERT, NEAR_ROAD_FRAG, { uSolid: { value: 1 } }), castMat(ROAD_VERT)];
  const roadMat = mat(ROAD_ON, NEAR_ROAD_FRAG, { uSolid: { value: 0 } });
  Object.assign(roadMat, { transparent: true, depthWrite: false });

  const slopes = createSlopeLayer(ground, shared, tone, repaint);

  const add = (g: BufferGeometry, m: ShaderMaterial, cast: ShaderMaterial | null, order = 0) => {
    const mesh = new Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    mesh.visible = false;
    scene.add(mesh);
    const c = cast && new Mesh(g, cast);
    if (c) {
      c.frustumCulled = false;
      castScene.add(c);
    }
    return mesh;
  };
  const dyn = (g: InstancedBufferGeometry, name: string, n: number, size: number) => {
    const a = new InstancedBufferAttribute(new Float32Array(n * size), size);
    a.setUsage(DynamicDrawUsage);
    g.setAttribute(name, a);
    return a;
  };
  /**
   * Đưa `n` phần tử đầu lên card. Bộ đệm vừa vẽ khung trước còn đang được card đọc, ghi đè lên là phải đứng chờ card xong việc
   * (tới 150 ms mỗi lần ở Tràng An). Nên có hai bộ đệm thay phiên, cùng đọc một mảng.
   */
  const spare = new Map<BufferAttribute, BufferAttribute>();
  const commit = (g: BufferGeometry, name: string, n: number) => {
    const was = g.getAttribute(name) as BufferAttribute;
    let a = spare.get(was);
    if (!a) {
      a = was instanceof InstancedBufferAttribute ? new InstancedBufferAttribute(was.array, was.itemSize) : new BufferAttribute(was.array, was.itemSize);
      a.setUsage(DynamicDrawUsage);
      spare.set(was, a).set(a, was);
    }
    a.clearUpdateRanges();
    a.addUpdateRange(0, n * a.itemSize);
    a.needsUpdate = true;
    g.setAttribute(name, a);
  };
  const kits = Array.from({ length: KIT_COUNT + MODEL_COUNT * 2 }, (_, i) => {
    const max = i >= KIT_COUNT && i < KIT_COUNT + MODEL_COUNT ? MAX_MODELS : HOUSE_BUDGET;
    const g = new InstancedBufferGeometry();
    g.instanceCount = 0;
    const a = { pos: dyn(g, "aPos", max, 3), size: dyn(g, "aSize", max, 4), depth: dyn(g, "aDepth", max, 4), tone: dyn(g, "aTone", max, 4), meta: dyn(g, "aMeta", max, 3) };
    dyn(g, "aFree", max, 3).array.fill(-50);
    return { g, a, max, mesh: add(g, kitMat, kitCast) };
  });
  kitTemplates().forEach((t, i) => applyKit(kits[i].g, t));
  const rows = (max: number, m: ShaderMaterial, cast: ShaderMaterial) => {
    const g = new InstancedBufferGeometry();
    g.instanceCount = 0;
    return { g, max, at: dyn(g, "aAt", max, 4), shape: dyn(g, "aShape", max, 4), mesh: add(g, m, cast) };
  };
  const [rockMat, rockCast] = [mat(ROCK_VERT, ROCK_FRAG, slopes.rock), castMat(ROCK_VERT)];
  const rocks = Array.from({ length: ROCK_KINDS }, () => rows(MAX_ROCKS, rockMat, rockCast));
  for (const t of rocks) primer(t.g, true).setAttribute("aDim", new BufferAttribute(new Float32Array(3), 1));
  const sets = { trees: rows(MAX_TREES, treeMat, treeCast), far: rows(MAX_POLES, floraMat, floraCast), rails: rows(MAX_SPANS, solidMat, solidCast), piers: rows(MAX_SPANS, solidMat, solidCast), poles: rows(MAX_NEAR_POLES, poleMat, poleCast) };
  for (const name of ["rails", "piers", "poles"] as const) primer(sets[name].g, true);
  sets.trees.g.setAttribute("position", new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  const pole = poleTemplate();
  sets.far.g.setAttribute("position", pole.position);
  sets.far.g.setAttribute("normal", pole.normal);
  sets.far.g.setAttribute("aPart", pole.part);

  // Các chương trình vẽ dài, card mất hơn một giây mới liên kết xong. Cho biên dịch ở nền ngay từ lúc mở trang;
  // cảnh gần chỉ hiện khi xong, nên phóng vào lần đầu không đứng hình.
  // Danh thắng (landmark-layer.ts) chỉ dựng khi bay tới gần: mồi trước hai chương trình cùng nội dung, three.js sẽ dùng lại.
  const [markMat, markShade] = [mat(LANDMARK_VERT, LANDMARK_FRAG), mat(LANDMARK_SHADOW_VERT, SHADOW_FRAG)];
  markShade.transparent = true;
  for (const [m, to, normal] of [[roadMat, scene, false], [deckMat, scene, false], [deckCast, castScene, false], [markMat, scene, true], [markShade, scene, true]] as const) {
    const blank = new Mesh(primer(new BufferGeometry(), normal), m);
    blank.visible = false;
    to.add(blank);
  }
  let compiled: "not" | "building" | "done" = "not";
  const compile = (renderer: WebGLRenderer) => {
    compiled = "building";
    const main = renderer.compileAsync(scene, new Camera());
    // Tấm bóng vẽ vào khung riêng nên là chương trình khác: phải biên dịch khi đang trỏ vào khung đó.
    renderer.setRenderTarget(tight.target);
    const cast = renderer.compileAsync(castScene, new Camera());
    renderer.setRenderTarget(null);
    const done = () => {
      compiled = "done";
      repaint();
    };
    Promise.all([main, cast]).then(done, done);
  };

  let modelsReady = false;
  let solidsReady = false;
  let rocksReady = false;
  const load = (name: string) => fetch(`/geo3d/vat-lieu/${name}.bin`, { signal: abort.signal }).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status)))));
  const missing = (what: string) => (e: unknown) => {
    if (!abort.signal.aborted) console.warn(`Không nạp được ${what}, dùng khuôn gọn:`, e);
  };
  const towers = createTowers({ shared, castU, scene, castScene, load, repaint });
  Promise.all([load("nha"), load("nha-xa")])
    .then((files) => {
      if (abort.signal.aborted) return;
      files.flatMap(parseModels).forEach((t, i) => applyKit(kits[KIT_COUNT + i].g, t));
      modelsReady = dirty = true;
      repaint();
    })
    .catch(missing("mẫu nhà 3D"));
  load("cau")
    .then((buf) => {
      if (abort.signal.aborted) return;
      const parsed = parseSolids(buf, []);
      for (const name of ["rails", "piers", "poles"] as const) {
        const from = parsed[SOLID[name]];
        for (const k of ["position", "normal", "aColor"]) sets[name].g.setAttribute(k, from.getAttribute(k));
        sets[name].g.setIndex(from.getIndex());
      }
      solidsReady = dirty = true;
      repaint();
    })
    .catch(missing("mẫu cầu, cột điện 3D"));
  load("tang-da")
    .then((buf) => {
      if (abort.signal.aborted) return;
      parseRocks(buf).forEach((t, i) => applyRock(rocks[i].g, t));
      rocksReady = dirty = true;
      repaint();
    })
    .catch(missing("mẫu tảng đá 3D"));

  // Mặt đất: mỗi ô nhỏ một lưới 8 × 8, thứ tự đỉnh cố định nên chỉ phải chép vị trí.
  const PER = (GRID + 1) ** 2;
  const groundGeo = new BufferGeometry();
  const groundPos = new BufferAttribute(new Float32Array(MAX_CELLS * PER * 3), 3);
  groundPos.setUsage(DynamicDrawUsage);
  groundGeo.setAttribute("position", groundPos);
  const quads = new Uint32Array(MAX_CELLS * GRID * GRID * 6);
  for (let c = 0, q = 0; c < MAX_CELLS; c++)
    for (let r = 0; r < GRID; r++)
      for (let i = 0; i < GRID; i++) {
        const a = c * PER + r * (GRID + 1) + i;
        const d = a + GRID + 1;
        for (const v of [a, d, a + 1, a + 1, d, d + 1]) quads[q++] = v;
      }
  groundGeo.setIndex(new BufferAttribute(quads, 1));
  const groundMesh = add(groundGeo, groundMat, null, -1);

  // ---- Xếp dữ liệu quanh điểm nhìn ----
  const filled = { x: Infinity, y: Infinity, r: 0, ready: 0, eye: new Vector3(Infinity, 0, 0) };
  let dirty = true;
  let shadowDirty = false;
  let sharpNow = 0;
  let lastFill = 0;
  let lastTick = 0;
  let shown = { houses: 0, models: 0, trees: 0 };

  const ring = (at: Point, r: number) => {
    const { cx, cy } = slotOf(at.x, at.y);
    const n = Math.ceil(r / cell) + 1;
    const out: { cx: number; cy: number; d: number }[] = [];
    for (let j = -n; j <= n; j++)
      for (let i = -n; i <= n; i++) {
        const m = cellMid(cx + i, cy + j);
        const d = Math.hypot(m.x - at.x, m.y - at.y);
        if (d < r + cell * 0.71) out.push({ cx: cx + i, cy: cy + j, d });
      }
    return out.sort((a, b) => a.d - b.d);
  };

  const fill = (at: Point, r: number, eye: Vector3) => {
    const nk = new Array<number>(kits.length).fill(0);
    const nr = new Array<number>(ROCK_KINDS).fill(0);
    const ns = { trees: 0, far: 0, rails: 0, piers: 0, poles: 0 };
    const [treeAt, treeShapes] = [sets.trees.at.array, sets.trees.shape.array];
    let total = 0;
    let cells = 0;
    let ready = r;
    for (const { cx, cy, d } of ring(at, r)) {
      const b = built.get(cellKey(cx, cy));
      // Ô chưa dựng hoặc hết chỗ: vùng chi tiết dừng trước ô đó, phía ngoài vẫn là khối gọn.
      if (!b || total + b.n > HOUSE_BUDGET || cells >= MAX_CELLS) {
        ready = Math.min(ready, Math.max(d - cell * 0.71, 0));
        break;
      }
      total += b.n;
      (groundPos.array as Float32Array).set(b.ground, cells++ * PER * 3);
      for (let i = 0; i < b.n; i++) {
        const o = b.at.subarray(i * 11, i * 11 + 11);
        const look = b.looks[i];
        let use: number = look.kit;
        const dist = Math.hypot(o[0] - eye.x, o[1] - eye.y, o[2] - eye.z);
        if (look.tall && towers.put(o, look.eave, dist)) continue;
        if (modelsReady && o[10] >= 0 && dist < BLOCK_M) use = KIT_COUNT + o[10] + (dist < MODEL_M && nk[KIT_COUNT + o[10]] < MAX_MODELS ? 0 : MODEL_COUNT);
        const j = nk[use]++;
        const { a } = kits[use];
        a.pos.setXYZ(j, o[0], o[1], o[2]);
        a.size.setXYZW(j, o[3], o[4], look.eave, o[5]);
        a.depth.setXYZW(j, 0, 0, 0, o[9]);
        a.tone.setXYZW(j, o[6], o[7], o[8], look.kit);
        a.meta.setXYZ(j, 0, look.floors, look.rise);
      }
      const m = cellMid(cx, cy);
      const away = Math.hypot(m.x - eye.x, m.y - eye.y, b.ground[2] - eye.z);
      const keep = Math.min(Math.max(THIN_M / away, 0.26), 1);
      const grow = Math.min(1 / Math.sqrt(keep), 1.6);
      const { far, poles } = sets;
      for (let q = 0; q < b.trees.length && ns.trees < MAX_TREES; q += 8) {
        if (keep < 1 && thinRank(b.trees[q + 3]) > keep) continue;
        const j = ns.trees++ * 4;
        // Hàng trăm nghìn cây mỗi lượt: ghi thẳng vào mảng, nhanh gấp mấy lần setXYZW.
        for (let e = 0; e < 4; e++) {
          treeAt[j + e] = b.trees[q + e];
          treeShapes[j + e] = b.trees[q + 4 + e];
        }
        treeShapes[j] *= grow;
        treeShapes[j + 1] *= 1 + (grow - 1) * 0.35;
      }
      for (let q = 0; rocksReady && away < ROCK_M[1] + cell && q < b.rocks.length; q += 4) {
        const k = Math.floor(b.rocks[q + 3] * 997) % ROCK_KINDS;
        if (nr[k] < MAX_ROCKS) (rocks[k].at.array as Float32Array).set(b.rocks.subarray(q, q + 4), nr[k]++ * 4);
      }
      for (let q = 0; away < BLOCK_M && q < b.poles.length; q += 8) {
        const p = b.poles;
        if (solidsReady && ns.poles < MAX_NEAR_POLES && away < MODEL_M * 1.5) {
          poles.at.setXYZW(ns.poles, p[q], p[q + 1], p[q + 2], p[q + 6] - Math.PI / 2);
          poles.shape.setXYZW(ns.poles++, 1, 1, 1, 0);
        } else if (ns.far < MAX_POLES) {
          far.at.setXYZW(ns.far, p[q], p[q + 1], p[q + 2], p[q + 3]);
          far.shape.setXYZW(ns.far++, p[q + 4], p[q + 5], p[q + 6], p[q + 7]);
        }
      }
    }
    for (const t of tiles.values())
      for (const name of ["rails", "piers"] as const)
        for (let q = 0, s = t[name]; solidsReady && q < s.length && ns[name] < MAX_SPANS; q += 8) {
          if ((s[q] - at.x) ** 2 + (s[q + 1] - at.y) ** 2 > ready * ready * 0.8) continue;
          sets[name].at.setXYZW(ns[name], s[q], s[q + 1], s[q + 2], s[q + 3]);
          sets[name].shape.setXYZW(ns[name]++, s[q + 4], s[q + 5], s[q + 6], s[q + 7]);
        }
    towers.commit();
    kits.forEach((t, i) => {
      t.g.instanceCount = nk[i];
      t.mesh.visible = nk[i] > 0;
      if (nk[i]) for (const name of ["aPos", "aSize", "aDepth", "aTone", "aMeta"]) commit(t.g, name, nk[i]);
    });
    for (const name of ["trees", "far", "rails", "piers", "poles"] as const) {
      const t = sets[name];
      t.g.instanceCount = ns[name];
      t.mesh.visible = ns[name] > 0;
      if (ns[name]) for (const a of ["aAt", "aShape"]) commit(t.g, a, ns[name]);
    }
    rocks.forEach((t, i) => {
      t.g.instanceCount = nr[i];
      t.mesh.visible = nr[i] > 0;
      if (nr[i]) commit(t.g, "aAt", nr[i]);
    });
    commit(groundGeo, "position", cells * PER);
    groundGeo.setDrawRange(0, cells * GRID * GRID * 6);
    groundMesh.visible = cells > 0;
    Object.assign(filled, { x: at.x, y: at.y, r, ready });
    filled.eye.copy(eye);
    shown = { houses: total, models: nk.slice(KIT_COUNT, KIT_COUNT + MODEL_COUNT).reduce((a, b) => a + b, 0), trees: ns.trees };
    shadowDirty = true;
  };

  const sunCam = new OrthographicCamera();
  const castCam = new Camera();
  /** Lần đầu đổ cả ba tấm; sau đó mỗi khung hình một tấm, để không dồn hết vào một khung. */
  let turn = 0;
  const castShadows = (renderer: WebGLRenderer, sharp: number) => {
    const all = shadowU.uShadowOn.value === 0;
    const c = new Vector3(filled.x, filled.y, zAt(filled.x, filled.y));
    // MapLibre ép hẹp dải độ sâu cho lớp 3D; tấm bóng cần trọn dải 0–1.
    const gl = renderer.getContext();
    const range = [...depthRangeOf(gl)] as const;
    gl.depthRange(0, 1);
    for (const pass of all ? passes : [passes[turn]]) {
      const over = pass === down;
      const dir = over ? new Vector3(0, 0, 1) : (u.uSun.value as Vector3);
      const reach = pass === wide ? Math.min(Math.max(filled.ready, sharp) * 1.02, SHADOW_MAX_M) : sharp;
      Object.assign(sunCam, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: over ? 401 : 3601 });
      sunCam.up.set(0, over ? 1 : 0, over ? 0 : 1);
      sunCam.position.copy(c).addScaledVector(dir, over ? 200 : 1800);
      sunCam.lookAt(c);
      sunCam.updateMatrixWorld();
      sunCam.updateProjectionMatrix();
      pass.mat.multiplyMatrices(sunCam.projectionMatrix, sunCam.matrixWorldInverse);
      (castU.uShadowMat.value as Matrix4).copy(pass.mat);
      (castU.uCastDir.value as Vector3).copy(dir);
      renderer.setRenderTarget(pass.target);
      renderer.clear(true, true, false);
      renderer.render(castScene, castCam);
    }
    renderer.setRenderTarget(null);
    gl.depthRange(range[0], range[1]);
    shadowU.uShadowOn.value = 1;
    turn = all ? 0 : (turn + 1) % 3;
    shadowDirty = turn !== 0;
    if (!shadowDirty) sharpNow = sharp;
  };

  const rebase = (c: Point) => {
    epoch++;
    for (const k of [...tiles.keys()]) dropTile(k);
    built.clear();
    heights.clear();
    surfOwner.fill("");
    Object.assign(origin, { x: Math.floor(c.x * N) / N, y: Math.floor(c.y * N) / N });
    lat0 = Math.atan(Math.sinh(Math.PI * (1 - 2 * c.y)));
    unit = 1 / (2 * Math.PI * EARTH_M * Math.cos(lat0));
    side = 1 / N / unit;
    cell = side / SUB;
    surfAt.set(((origin.x * N) % SURF) / SURF, ((origin.y * N) % SURF) / SURF, 1 / side / SURF);
    flood.reset();
    roofs.dispose();
    roofs = createRoofImagery(imageryUrl ?? (() => ""), origin, unit, imageryUrl != null);
    bindRoofs();
    Object.assign(filled, { x: Infinity, y: Infinity, r: 0, ready: 0 });
    near.z = 0;
    placed = true;
  };

  const camera = new Camera();
  camera.matrixAutoUpdate = false;
  const m = new Matrix4();
  const eye4 = new Vector4();
  const started = performance.now();

  return {
    /** Gọi mỗi khung hình, trước khi vẽ khối gọn. `c`: tâm màn theo Mercator; `up`: Mercator trên một mét chiều cao. */
    update(renderer: WebGLRenderer, main: ArrayLike<number>, c: Point, up: number, zoom: number): boolean {
      knowUnpack(renderer);
      if (compiled === "not") compile(renderer);
      if (zoom > SLOPE_ZOOM) {
        tone.update(renderer, c);
        const wet = surfWaiting.shift();
        if (wet) {
          surfPiece.image.data = wet.data;
          renderer.copyTextureToTexture(surfPiece, surfTex, null, wet.at);
          if (surfWaiting.length) repaint();
        }
        tone.place(toneFar.value, { ...c, unit: 1 / (2 * Math.PI * EARTH_M * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - 2 * c.y))))) });
        slopes.update(renderer, main, c, up, { ...origin, unit });
      }
      steep = zoom > SLOPE_ZOOM;
      if (!placed || Math.hypot(c.x - origin.x, c.y - origin.y) / unit > REBASE_M) {
        if (zoom < 14) {
          // Bay thẳng tới nơi khác ở mức nhìn xa: cảnh gần của chỗ cũ phải ẩn ngay, không thì nó dính theo tâm nhìn.
          scene.visible = false;
          return false;
        }
        rebase(c);
      }
      camera.projectionMatrix.fromArray(main as number[]).multiply(m.makeTranslation(origin.x, origin.y, 0)).multiply(m.makeScale(unit, -unit, up));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      ground.place(u, { x: origin.x, y: origin.y, unit });
      tone.place(toneNear.value, { x: origin.x, y: origin.y, unit });
      const eye = u.uEye.value as Vector3;
      eye.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      const focus = { x: (c.x - origin.x) / unit, y: (origin.y - c.y) / unit };
      const floor = zAt(focus.x, focus.y);
      const far = Math.hypot(eye.x - focus.x, eye.y - focus.y, eye.z - floor);
      const now = performance.now();
      const dt = Math.min((now - lastTick) / 1000, 0.1);
      lastTick = now;
      u.uFogFar.value = Math.max(26000, eye.z * 7);
      u.uLift.value = 0.3 + Math.max(eye.z - floor, 0) * 0.0012;
      u.uClock.value = ((now - started) / 1000) % 3600;
      if (far > FAR_M || zoom < 14) {
        near.z = 0;
        shadowU.uShadowOn.value = 0;
        filled.x = Infinity;
        scene.visible = false;
        return false;
      }
      scene.visible = true;
      flood.update(focus, origin, unit);
      placeFresh(c);
      let busy = imageryUrl ? roofs.update(renderer, c, zoom) : false;
      const radius = Math.min(Math.max(far * 1.15, 620), NEAR_MAX_M) * Math.min((FAR_M - far) / 1200, 1);

      // Xin các ô z14 chạm vùng cần dựng, gần trước.
      const reach = (radius + cell * 2.5) / side;
      const [tx, ty] = [gx(focus.x), gy(focus.y)];
      const wanted: { key: string; x: number; y: number; d: number }[] = [];
      for (let y = Math.floor(ty - reach); y <= ty + reach; y++) for (let x = Math.floor(tx - reach); x <= tx + reach; x++) wanted.push({ key: `${x}/${y}`, x, y, d: Math.hypot(x + 0.5 - tx, y + 0.5 - ty) });
      wanted.sort((a, b) => a.d - b.d);
      for (const { key, x, y } of wanted) {
        let t = tiles.get(key);
        if (t?.state === "failed" && now > t.retryAt) {
          dropTile(key);
          t = undefined;
        }
        if (!t) {
          const lists = () => Array.from({ length: SUB * SUB }, (): number[] => []);
          const made: Tile = { x, y, state: "loading", retryAt: 0, h: null, surf: null, wet: null, fresh: null, pond: null, houses: lists(), roads: lists(), poles: lists(), rails: new Float32Array(), piers: new Float32Array(), meshes: [], casts: [] };
          tiles.set(key, made);
          loadTile(made, epoch)
            .catch(() => Object.assign(made, { state: "failed", retryAt: performance.now() + 5000 }))
            .finally(repaint);
        } else if (t.state === "ready") paintSurface(key, t);
        if (t?.state !== "ready") busy = true;
      }
      if (tiles.size > KEEP_TILES) {
        const keep = new Set(wanted.map((w) => w.key));
        const spare = [...tiles.entries()].filter(([k, t]) => !keep.has(k) && t.state !== "loading").sort(([, a], [, b]) => Math.hypot(b.x - tx, b.y - ty) - Math.hypot(a.x - tx, a.y - ty));
        for (const [k] of spare.slice(0, tiles.size - KEEP_TILES)) dropTile(k);
      }

      const begun = performance.now();
      let count = 0;
      let queued = false;
      for (const { cx, cy } of ring(focus, radius + cell)) {
        const k = cellKey(cx, cy);
        const have = built.get(k);
        if (have) {
          count += have.n;
          if (count > HOUSE_BUDGET * 1.15) break;
          continue;
        }
        busy = true;
        if (performance.now() - begun > BUILD_MS) break;
        const around = neighbours(cx, cy);
        const mid = cellMid(cx, cy);
        // Có ảnh rồi hẵng dựng, để nhà không đổi màu, đổi kiểu sau khi đã hiện.
        // Chỉ ô gần tâm nhất còn thiếu được chen lên đầu hàng tải: ô nào cũng chen thì ô xa nhất, hỏi sau cùng, lại tải trước.
        if (!around) continue;
        if (!roofs.survey(mid.x, mid.y, cell / 2 + 4, !queued)) {
          queued = true;
          continue;
        }
        built.set(k, buildCell(cx, cy, around));
        dirty = true;
      }

      const moved = Math.hypot(focus.x - filled.x, focus.y - filled.y) > Math.max(radius * 0.07, 30) || Math.abs(radius - filled.r) > radius * 0.08 || (far < 900 && now - lastFill > 400 && eye.distanceTo(filled.eye) > Math.max(far * 0.12, 25));
      if ((moved && now - lastFill > 60) || (dirty && now - lastFill > 350)) {
        fill(focus, radius, eye);
        dirty = false;
        lastFill = now;
      }
      if (compiled !== "done") {
        near.z = 0;
        return true;
      }
      // Nới từ từ; thu lại thì ngay, vì ngoài mức này không còn gì để vẽ.
      near.set(filled.x, filled.y, filled.ready < near.z ? filled.ready : near.z + (filled.ready - near.z) * Math.min(dt * 1.3, 1));
      if (filled.ready - near.z > 2) busy = true;
      const sharp = Math.min(Math.max(far * 0.9, 190), 620);
      if (shadowDirty || Math.abs(sharp - sharpNow) > sharpNow * 0.25) castShadows(renderer, sharp);
      return busy || dirty || moved;
    },
    /** Vùng đang có nhà chi tiết, theo hệ mét có gốc ở `c`: khối gọn trong vùng này nhường chỗ. */
    region(c: Point, flat: number, out: Vector3) {
      if (!scene.visible || !placed) return out.set(0, 0, 0);
      const k = unit / flat;
      return out.set((origin.x - c.x) / flat + near.x * k, (c.y - origin.y) / flat + near.y * k, near.z * k);
    },
    render(renderer: WebGLRenderer) {
      if (steep) slopes.render(renderer);
      if (scene.visible && near.z > 1) renderer.render(scene, camera);
    },
    setFlood(shapes: FloodShape[]) {
      flood.set(shapes);
      repaint();
    },
    /** Ảnh cây chụp sẵn, để lớp cây xa dùng chung. */
    foliage: { ...materials.uniforms, ...tone.uniforms, uToneAt: toneFar } as Record<string, IUniform>,
    stats: () => ({ ...shown, tone: tone.stats(), radius: Math.round(near.z), ready: Math.round(filled.ready), wanted: Math.round(filled.r), tiles: tiles.size, cells: built.size,
      /** Đếm nhà, cây chìm hay lơ lửng trong vùng nhìn gần, và ở 4000 điểm rải tới 9 km. `fixed`: giả sử không có tấm độ cao. */
      footing: (terrain: unknown, fixed = false) => {
        const [houses, trees, wide]: [number, number, number, number][][] = [[], [], []];
        for (const b of built.values()) {
          for (let i = 0; i < b.n; i++) houses.push([b.at[i * 11], b.at[i * 11 + 1], b.at[i * 11 + 2], b.looks[i].eave]);
          for (let q = 0; q < b.trees.length; q += 40) trees.push([b.trees[q], b.trees[q + 1], b.trees[q + 2], b.trees[q + 5]]);
        }
        for (let i = 0; i < 4000; i++) {
          const [r, a] = [Math.sqrt(i / 4000) * 9000, i * 2.39996];
          const [x, y] = [filled.x + Math.cos(a) * r, filled.y + Math.sin(a) * r];
          wide.push([x, y, zAt(x, y), 8]);
        }
        return measureFooting(terrain, ground, { x: origin.x, y: origin.y, unit }, { houses, trees, wide }, !fixed);
      },
    }),
    dispose() {
      abort.abort();
      epoch++;
      for (const k of [...tiles.keys()]) dropTile(k);
      towers.dispose();
      for (const x of mats) x.dispose();
      for (const t of [...kits, ...Object.values(sets)]) t.g.dispose();
      groundGeo.dispose();
      for (const p of passes) p.target.dispose();
      for (const t of [surfTex, surfPiece, dry]) t.dispose();
      flood.dispose();
      roofs.dispose();
      slopes.dispose();
      tone.dispose();
      materials.dispose();
    },
  };
}
