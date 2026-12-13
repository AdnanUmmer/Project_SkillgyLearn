/* Skillgy Learn: hero 3D object.
 * A noise-displaced glossy orb in brand purple/orange, ringed by orbiting particles.
 * Reacts to pointer and scroll. Falls back silently when WebGL is unavailable,
 * and renders a single static frame for users who prefer reduced motion.
 */
import * as THREE from "../vendor/three/three.module.js";

const canvas = document.getElementById("hero-canvas");
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function webglAvailable() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
  } catch (e) {
    return false;
  }
}

if (canvas && webglAvailable()) init();
else if (canvas) canvas.remove();

function init() {
  const isSmall = window.innerWidth < 768;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: !isSmall, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, isSmall ? 1.5 : 2));
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100);
  camera.position.set(0, 0, 7);

  // ---------- Orb ----------
  const NOISE = /* glsl */ `
    // 3D simplex noise, Ashima Arts / Stefan Gustavson (MIT).
    vec3 mod289(vec3 x){return x-floor(x*(1.0/289.0))*289.0;}
    vec4 mod289(vec4 x){return x-floor(x*(1.0/289.0))*289.0;}
    vec4 permute(vec4 x){return mod289(((x*34.0)+1.0)*x);}
    vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-0.85373472095314*r;}
    float snoise(vec3 v){
      const vec2 C=vec2(1.0/6.0,1.0/3.0);const vec4 D=vec4(0.0,0.5,1.0,2.0);
      vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);
      vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.0-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);
      vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;
      i=mod289(i);
      vec4 p=permute(permute(permute(i.z+vec4(0.0,i1.z,i2.z,1.0))+i.y+vec4(0.0,i1.y,i2.y,1.0))+i.x+vec4(0.0,i1.x,i2.x,1.0));
      float n_=0.142857142857;vec3 ns=n_*D.wyz-D.xzx;
      vec4 j=p-49.0*floor(p*ns.z*ns.z);vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.0*x_);
      vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.0-abs(x)-abs(y);
      vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
      vec4 s0=floor(b0)*2.0+1.0;vec4 s1=floor(b1)*2.0+1.0;vec4 sh=-step(h,vec4(0.0));
      vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
      vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
      vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
      p0*=norm.x;p1*=norm.y;p2*=norm.z;p3*=norm.w;
      vec4 m=max(0.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.0);m=m*m;
      return 42.0*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));
    }`;

  const uniforms = {
    uTime: { value: 0 },
    uAmp: { value: 0.32 },
    uFreq: { value: 1.25 },
    uScroll: { value: 0 },
    uPurple: { value: new THREE.Color("#8b4dff") },
    uDeep: { value: new THREE.Color("#2a0f66") },
    uOrange: { value: new THREE.Color("#ff7a1a") },
  };

  const orbMaterial = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: /* glsl */ `
      uniform float uTime; uniform float uAmp; uniform float uFreq; uniform float uScroll;
      varying vec3 vNormal; varying vec3 vView; varying float vDisp;
      ${NOISE}
      float disp(vec3 p){ return snoise(p*uFreq + vec3(uTime*0.25, uTime*0.18, uScroll*2.0)) * uAmp; }
      void main(){
        vec3 p = position;
        float d = disp(normalize(p));
        vec3 displaced = p + normal * d;
        // Recompute the normal from neighbouring displaced points.
        vec3 t = normalize(cross(normal, vec3(0.0,1.0,0.0) + 0.0001));
        vec3 b = normalize(cross(normal, t));
        float e = 0.01;
        vec3 pt = p + t*e; vec3 pb = p + b*e;
        vec3 dt = pt + normalize(pt) * disp(normalize(pt));
        vec3 db = pb + normalize(pb) * disp(normalize(pb));
        vec3 n = normalize(cross(dt - displaced, db - displaced));
        if (dot(n, normal) < 0.0) n = -n;
        vDisp = d;
        vec4 mv = modelViewMatrix * vec4(displaced, 1.0);
        vNormal = normalize(normalMatrix * n);
        vView = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uPurple; uniform vec3 uDeep; uniform vec3 uOrange; uniform float uScroll;
      varying vec3 vNormal; varying vec3 vView; varying float vDisp;
      void main(){
        vec3 n = normalize(vNormal);
        float fres = pow(1.0 - max(dot(n, vView), 0.0), 2.6);
        vec3 L1 = normalize(vec3(-0.6, 0.8, 0.6));
        vec3 L2 = normalize(vec3(0.9, -0.4, 0.4));
        float diff = max(dot(n, L1), 0.0);
        float rim2 = max(dot(n, L2), 0.0);
        float spec = pow(max(dot(reflect(-L1, n), vView), 0.0), 48.0);
        float mixAmt = smoothstep(-0.25, 0.35, vDisp) ;
        vec3 base = mix(uDeep, uPurple, diff * 0.9 + 0.1);
        base = mix(base, uOrange, clamp(mixAmt * 0.55 + rim2 * 0.65 + uScroll * 0.35, 0.0, 1.0) * 0.85);
        vec3 col = base + fres * mix(uPurple, uOrange, 0.5) * 1.1 + spec * 0.9;
        gl_FragColor = vec4(col, 1.0);
      }`,
  });

  const detail = isSmall ? 64 : 128;
  const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(1.35, detail), orbMaterial);

  // ---------- Orbiting particle ring ----------
  const COUNT = isSmall ? 900 : 2200;
  const pos = new Float32Array(COUNT * 3);
  const col = new Float32Array(COUNT * 3);
  const purple = new THREE.Color("#a77bff");
  const orange = new THREE.Color("#ff9a4d");
  for (let i = 0; i < COUNT; i++) {
    const a = Math.random() * Math.PI * 2;
    const r = 2.0 + Math.pow(Math.random(), 1.6) * 1.6;
    pos[i * 3] = Math.cos(a) * r;
    pos[i * 3 + 1] = (Math.random() - 0.5) * 0.18 * r;
    pos[i * 3 + 2] = Math.sin(a) * r;
    const c = Math.random() < 0.65 ? purple : orange;
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
  }
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  pGeo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  const ring = new THREE.Points(pGeo, new THREE.PointsMaterial({
    size: isSmall ? 0.03 : 0.022, vertexColors: true, transparent: true, opacity: 0.85,
    depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true,
  }));
  ring.rotation.x = 0.42;
  ring.rotation.z = -0.18;

  const group = new THREE.Group();
  group.add(orb, ring);
  scene.add(group);

  // ---------- Layout ----------
  let baseX = 0, baseY = 0, baseScale = 1;
  function resize() {
    const w = window.innerWidth, h = window.innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    // Sit to the right on wide screens, behind the headline on narrow ones.
    if (w >= 1024) { baseX = 1.75; baseY = 0.2; baseScale = 0.82; }
    else if (w >= 640) { baseX = 1.1; baseY = 0.7; baseScale = 0.7; }
    else { baseX = 0.75; baseY = 1.55; baseScale = 0.5; }
  }
  resize();
  window.addEventListener("resize", resize);

  // ---------- Input ----------
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  if (!reduceMotion) {
    window.addEventListener("pointermove", (e) => {
      pointer.tx = (e.clientX / window.innerWidth) * 2 - 1;
      pointer.ty = (e.clientY / window.innerHeight) * 2 - 1;
    }, { passive: true });
  }

  let scrollTarget = 0, scroll = 0;
  const readScroll = () => {
    // 0 at top, 1 after 1.5 viewport heights.
    scrollTarget = Math.min(window.scrollY / (window.innerHeight * 1.5), 1);
  };
  window.addEventListener("scroll", readScroll, { passive: true });
  readScroll();

  // ---------- Loop ----------
  let visible = true;
  const start = performance.now();
  let last = start;
  let rafId = 0;

  function frame(now) {
    const dt = Math.min((now - last) / 1000, 0.05);
    last = now;
    const t = (now - start) / 1000;

    scroll += (scrollTarget - scroll) * Math.min(dt * 6, 1);
    pointer.x += (pointer.tx - pointer.x) * Math.min(dt * 3, 1);
    pointer.y += (pointer.ty - pointer.y) * Math.min(dt * 3, 1);

    uniforms.uTime.value = t;
    uniforms.uScroll.value = scroll;
    uniforms.uAmp.value = 0.3 + scroll * 0.25;

    // Scroll choreography: spin up, swing out to the right edge and sink, so the
    // statement text that follows stays readable.
    const s = baseScale * (1 + scroll * 0.25);
    group.scale.setScalar(s);
    group.position.x = baseX + scroll * 1.1 + pointer.x * 0.15;
    group.position.y = baseY - scroll * 2.2 - pointer.y * 0.12;
    orb.rotation.y = t * 0.15 + scroll * Math.PI * 1.2;
    orb.rotation.x = pointer.y * 0.25 + scroll * 0.6;
    ring.rotation.y = -t * 0.08 - scroll * Math.PI * 0.8;
    ring.rotation.x = 0.42 + scroll * 0.5 + pointer.y * 0.1;

    renderer.domElement.style.opacity = String(Math.max(0, 1 - Math.max(0, scroll - 0.35) * 1.7));

    renderer.render(scene, camera);
    if (visible && !reduceMotion) rafId = requestAnimationFrame(frame);
  }

  function setVisible(v) {
    if (v === visible) return;
    visible = v;
    if (v && !reduceMotion) { last = performance.now(); rafId = requestAnimationFrame(frame); }
    else cancelAnimationFrame(rafId);
  }

  // Stop rendering once the orb has faded out, and when the tab is hidden.
  window.addEventListener("scroll", () => setVisible(scrollTarget < 1 && !document.hidden), { passive: true });
  document.addEventListener("visibilitychange", () => setVisible(scrollTarget < 1 && !document.hidden));

  if (reduceMotion) {
    frame(start + 1000);
  } else {
    canvas.classList.add("is-entering");
    rafId = requestAnimationFrame(frame);
  }
}
