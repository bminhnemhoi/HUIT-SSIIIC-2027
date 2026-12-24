/** Lớp sóng khi lại gần biển: gợn, ánh trời, bọt chạy vào bãi. Cùng công thức màu với ô nước phủ địa hình nên không lộ ranh. */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import { BufferAttribute, BufferGeometry, Camera, Color, CustomBlending, DoubleSide, Matrix4, Mesh, OneFactor, OneMinusSrcAlphaFactor, Scene, ShaderMaterial, SrcAlphaFactor, Vector2, Vector3, Vector4, WebGLRenderer, ZeroFactor, type Texture } from "three";
import { SKY, SUN } from "@/components/province3d/palette";
import { rippleTexture } from "./sea-ripple";
import { SEA_WAVE_FRAG, SEA_WAVE_VERT } from "./sea-shaders";
import { seaTexture, type SeaTiles } from "./sea-tiles";
import { EARTH_M } from "./tiles";

export const SEA_LAYER_ID = "song-bien";
/** Xa hơn mức này thì gợn nhỏ hơn một điểm ảnh, ô nước phủ địa hình đã đủ. */
const MIN_ZOOM = 11.5;
/** Từ mức này sóng mới đủ to để thấy chuyển động, nên mới vẽ lại liên tục. */
const MOVE_ZOOM = 13.6;
const MAX_Z = 15;
const SHORE_PX = 1024;
const KEEP = 90;
const LOADING = 6;
const BORN_S = 0.7;
/** Đi xa gốc vân sóng hơn mức này (m) thì đặt gốc mới, để số thực 32 bit còn chính xác. */
const ANCHOR_M = 25000;

type Tile = { key: string; z: number; x: number; y: number; state: "loading" | "ready" | "none"; retryAt: number; born: number; seen: number; mesh: Mesh<BufferGeometry, ShaderMaterial> | null; sea: string; shore: Texture | null };

export type SeaLayer = CustomLayerInterface & { stats: () => { tiles: number; drawn: number; loading: number } };

export function createSeaLayer(ml: typeof import("maplibre-gl"), tiles: SeaTiles, still: () => boolean): SeaLayer {
  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  let gone = false;
  let loading = 0;
  let tick = 0;
  let drawn = 0;
  let canvasSize = "";
  const scene = new Scene();
  const camera = new Camera();
  camera.matrixAutoUpdate = false;
  const m = new Matrix4();
  const eye4 = new Vector4();
  const all = new Map<string, Tile>();
  /** Nhiều ô nhỏ dùng chung một ô số liệu. */
  const seas = new Map<string, { t: Texture; users: number }>();
  const plane = new BufferGeometry().setAttribute("position", new BufferAttribute(new Float32Array([0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0]), 3));
  const shared = {
    uEye: { value: new Vector3() },
    uSun: { value: new Vector3(...SUN).normalize() },
    uFog: { value: new Color().setStyle(SKY.fog, "srgb-linear") },
    uFogFar: { value: 30000 },
    uClock: { value: 0 },
    uAnchor: { value: new Vector2() },
    uReach: { value: 0 },
    uLift: { value: 0.6 },
    uRipple: { value: rippleTexture() },
  };
  const own = () => ({ uSea: { value: null as Texture | null }, uSeaAt: { value: new Vector3() }, uShore: { value: null as Texture | null }, uShoreAt: { value: new Vector3() }, uTile: { value: new Vector4() }, uBorn: { value: 0 } });
  const material = () =>
    new ShaderMaterial({
      vertexShader: SEA_WAVE_VERT,
      fragmentShader: SEA_WAVE_FRAG,
      uniforms: { ...shared, ...own() },
      side: DoubleSide,
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: SrcAlphaFactor,
      blendDst: OneMinusSrcAlphaFactor,
      blendSrcAlpha: ZeroFactor,
      blendDstAlpha: OneFactor,
    });
  const started = performance.now();
  let anchor = { x: 0, y: 0 };

  const load = async (t: Tile) => {
    loading++;
    try {
      const [part, shore] = await Promise.all([tiles.data(t.z, t.x, t.y), tiles.shore(t.z, t.x, t.y, SHORE_PX)]);
      if (gone || all.get(t.key) !== t) return;
      if (!part) return void (t.state = "none");
      const mat = material();
      let s = seas.get(part.key);
      if (!s) seas.set(part.key, (s = { t: seaTexture(part.img), users: 0 }));
      s.users++;
      t.sea = part.key;
      t.shore = shore && seaTexture(shore);
      mat.uniforms.uSea.value = s.t;
      (mat.uniforms.uSeaAt.value as Vector3).set(...part.at);
      mat.uniforms.uShore.value = t.shore ?? s.t;
      (mat.uniforms.uShoreAt.value as Vector3).set(0, 0, t.shore ? 1 : 0);
      t.mesh = new Mesh(plane, mat);
      t.mesh.frustumCulled = false;
      scene.add(t.mesh);
      t.born = performance.now();
      t.state = "ready";
    } catch {
      t.retryAt = performance.now() + 4000;
    } finally {
      loading--;
      map?.triggerRepaint();
    }
  };
  const drop = (t: Tile) => {
    all.delete(t.key);
    if (!t.mesh) return;
    scene.remove(t.mesh);
    t.mesh.material.dispose();
    t.shore?.dispose();
    const s = seas.get(t.sea)!;
    if (--s.users) return;
    s.t.dispose();
    seas.delete(t.sea);
  };

  return {
    id: SEA_LAYER_ID,
    type: "custom",
    renderingMode: "3d",
    onAdd(mm, gl) {
      map = mm;
      renderer = new WebGLRenderer({ canvas: mm.getCanvas(), context: gl, antialias: true });
      renderer.autoClear = false;
      renderer.debug.checkShaderErrors = false;
      const warm = new Scene().add(new Mesh(plane, material()));
      void renderer.compileAsync(warm, new Camera());
    },
    render(_gl, o: CustomRenderMethodInput) {
      if (!renderer || !map) return;
      const zoom = map.getZoom();
      drawn = 0;
      if (zoom < MIN_ZOOM) return;
      tick++;
      const c = ml.MercatorCoordinate.fromLngLat(map.getCenter(), 0);
      const lat = (map.getCenter().lat * Math.PI) / 180;
      const flat = 1 / (2 * Math.PI * EARTH_M * Math.cos(lat));
      camera.projectionMatrix.fromArray(o.defaultProjectionData.mainMatrix as unknown as number[]).multiply(m.makeTranslation(c.x, c.y, 0)).multiply(m.makeScale(flat, -flat, c.meterInMercatorCoordinateUnits()));
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      eye4.set(0, 0, 1, 0).applyMatrix4(camera.projectionMatrixInverse);
      const eye = shared.uEye.value.set(eye4.x / eye4.w, eye4.y / eye4.w, eye4.z / eye4.w);
      shared.uFogFar.value = Math.max(26000, eye.z * 7);
      shared.uReach.value = Math.min(Math.max(eye.z * 9, 6500), 40000) * Math.min((zoom - MIN_ZOOM) / 0.8, 1);
      shared.uLift.value = 0.5 + Math.max(eye.z, 0) * 0.0014;
      const now = performance.now();
      const frozen = still();
      shared.uClock.value = frozen ? 40 : ((now - started) / 1000) % 3600;
      if (Math.hypot(c.x - anchor.x, c.y - anchor.y) / flat > ANCHOR_M) anchor = { x: c.x, y: c.y };
      shared.uAnchor.value.set((anchor.x - c.x) / flat, (c.y - anchor.y) / flat);

      let growing = false;
      for (const t of all.values()) if (t.mesh) t.mesh.visible = false;
      for (const id of map.coveringTiles({ tileSize: 512, minzoom: 0, maxzoom: MAX_Z, roundZoom: true })) {
        const { z, x, y } = id.canonical;
        const key = `${z}/${x}/${y}`;
        const size = 1 / 2 ** z / flat;
        const [west, north] = [(x / 2 ** z - c.x) / flat, (c.y - y / 2 ** z) / flat];
        // Ô nằm ngoài tầm sóng thì khỏi tải.
        const [dx, dy] = [Math.max(west - eye.x, 0, eye.x - west - size), Math.max(north - size - eye.y, 0, eye.y - north)];
        if (Math.hypot(dx, dy, eye.z) > shared.uReach.value) continue;
        let t = all.get(key);
        if (t?.state === "loading" && t.retryAt && now > t.retryAt) {
          drop(t);
          t = undefined;
        }
        if (!t) {
          if (loading >= LOADING) {
            growing = true;
            continue;
          }
          t = { key, z, x, y, state: "loading", retryAt: 0, born: 0, seen: tick, mesh: null, sea: "", shore: null };
          all.set(key, t);
          void load(t);
        }
        t.seen = tick;
        if (!t.mesh) continue;
        const u = t.mesh.material.uniforms;
        (u.uTile.value as Vector4).set(west, north, size, 0);
        u.uBorn.value = Math.min((now - t.born) / 1000 / BORN_S, 1);
        if (u.uBorn.value < 1) growing = true;
        t.mesh.visible = true;
        drawn++;
      }
      if (all.size > KEEP) for (const t of [...all.values()].filter((x) => x.state !== "loading" && x.seen !== tick).sort((a, b) => a.seen - b.seen).slice(0, all.size - KEEP)) drop(t);
      if (drawn) {
        renderer.resetState();
        const { width, height } = renderer.domElement;
        if (canvasSize !== `${width}x${height}`) {
          canvasSize = `${width}x${height}`;
          renderer.setViewport(0, 0, width, height);
        }
        renderer.render(scene, camera);
        renderer.resetState();
      }
      if (growing || (drawn && !frozen && zoom > MOVE_ZOOM)) map.triggerRepaint();
    },
    onRemove() {
      gone = true;
      for (const t of [...all.values()]) drop(t);
      plane.dispose();
      shared.uRipple.value.dispose();
      renderer?.dispose();
      renderer = null;
      map = null;
    },
    stats: () => ({ tiles: all.size, drawn, loading }),
  };
}
