import * as THREE from 'three'

// A 21x21 grid of cubes shaped like a QR code. It reacts to the app state only:
//   analyzing: a light plane sweeps across the grid
//   benign:    cubes settle flat and ordered
//   malicious: cubes break apart and tilt
//   neutral:   flat, grey (idle or error; never looks like a verdict)
// One InstancedMesh, no downloaded assets.

export type LatticeMode = 'analyzing' | 'benign' | 'malicious' | 'neutral'

const N = 21
const SPACING = 0.215
const HALF = ((N - 1) * SPACING) / 2

const PALETTE: Record<LatticeMode, { on: number; off: number }> = {
  analyzing: { on: 0x312e81, off: 0xe2e8f0 },
  benign: { on: 0x047857, off: 0xd1fae5 },
  malicious: { on: 0xbe123c, off: 0xffe4e6 },
  neutral: { on: 0x334155, off: 0xe2e8f0 },
}

type Cell = {
  x: number
  z: number
  active: boolean
  finder: boolean
  y: number
  rx: number
  rz: number
  breakY: number
  breakRot: number
  color: THREE.Color
}

function buildCells(): Cell[] {
  const cells: Cell[] = []
  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const i = r * N + c
      const finder = (r < 7 && c < 7) || (r < 7 && c >= N - 7) || (r >= N - 7 && c < 7)
      let active: boolean
      if (finder) {
        const lr = r >= N - 7 ? r - (N - 7) : r
        const lc = c >= N - 7 ? c - (N - 7) : c
        active = lr === 0 || lr === 6 || lc === 0 || lc === 6 || (lr >= 2 && lr <= 4 && lc >= 2 && lc <= 4)
      } else if (r === 6 || c === 6) {
        active = (r + c) % 2 === 0
      } else {
        const h = Math.sin(i * 12.9898 + 78.233) * 43758.5453
        active = h - Math.floor(h) > 0.46
      }
      cells.push({
        x: c * SPACING - HALF,
        z: r * SPACING - HALF,
        active,
        finder,
        y: active ? 0.04 : -0.05,
        rx: 0,
        rz: 0,
        breakY: active ? 0.28 + (Math.sin(i * 27.3) * 0.5 + 0.5) * 0.9 : -0.05,
        breakRot: Math.cos(i * 19.1) * 0.5 * 0.55,
        color: new THREE.Color(0x334155),
      })
    }
  }
  return cells
}

/** Throws if WebGL is unavailable. Callers should fall back to a static image. */
export function createLattice(host: HTMLElement) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  host.appendChild(renderer.domElement)
  renderer.domElement.setAttribute('aria-hidden', 'true')

  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100)
  scene.add(new THREE.AmbientLight(0xffffff, 0.95))
  const key = new THREE.DirectionalLight(0xfffdf8, 1.3)
  key.position.set(8, 13, 10)
  scene.add(key)
  const rim = new THREE.DirectionalLight(0xdce6f2, 0.7)
  rim.position.set(-9, 7, -8)
  scene.add(rim)

  const group = new THREE.Group()
  group.rotation.set(0.32, -0.42, 0.04)
  scene.add(group)

  const plinthGeo = new THREE.BoxGeometry(5.1, 0.28, 5.1)
  const plinthMat = new THREE.MeshStandardMaterial({ color: 0xf1efea, roughness: 0.45, metalness: 0.08 })
  const plinth = new THREE.Mesh(plinthGeo, plinthMat)
  plinth.position.y = -0.22
  group.add(plinth)

  const cells = buildCells()
  const cubeGeo = new THREE.BoxGeometry(0.175, 0.16, 0.175)
  const cubeMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, metalness: 0.18 })
  const mesh = new THREE.InstancedMesh(cubeGeo, cubeMat, cells.length)
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage)
  group.add(mesh)

  const dummy = new THREE.Object3D()
  const target = new THREE.Color()
  const sweepColor = new THREE.Color(0x6366f1)

  let mode: LatticeMode = 'neutral'
  let reduced = false
  let scanZ = -2.5
  let raf = 0

  function draw(t: number, snap: boolean) {
    const rate = snap ? 1 : 0.1
    const pal = PALETTE[mode]
    const sweeping = mode === 'analyzing' && !snap

    if (!snap) {
      const speed = mode === 'analyzing' ? 0.45 : 0.22
      group.rotation.y = -0.42 + Math.sin(t * speed) * 0.18
      group.rotation.x = 0.32 + Math.cos(t * speed * 0.8) * 0.05
    } else {
      group.rotation.set(0.32, -0.42, 0.04)
    }
    if (sweeping) {
      scanZ += 0.14
      if (scanZ > 2.5) scanZ = -2.5
    }

    cells.forEach((c, i) => {
      let ty = c.active ? 0.04 : -0.05
      let trx = 0
      let trz = 0
      target.setHex(c.active ? pal.on : pal.off)

      if (sweeping && c.active) {
        const d = Math.abs(c.z - scanZ)
        if (d < 0.75) {
          const w = 1 - d / 0.75
          ty += w * w * 0.38
          target.lerp(sweepColor, w * 0.65)
        }
      } else if (mode === 'malicious' && c.active && !c.finder) {
        ty = c.breakY
        trx = c.breakRot
        trz = -c.breakRot * 0.65
      }

      c.y += (ty - c.y) * rate
      c.rx += (trx - c.rx) * rate
      c.rz += (trz - c.rz) * rate
      c.color.lerp(target, rate)

      dummy.position.set(c.x, c.y, c.z)
      dummy.rotation.set(c.rx, 0, c.rz)
      dummy.scale.set(1, c.active ? 1 : 0.22, 1)
      dummy.updateMatrix()
      mesh.setMatrixAt(i, dummy.matrix)
      mesh.setColorAt(i, c.color)
    })
    mesh.instanceMatrix.needsUpdate = true
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
    renderer.render(scene, camera)
  }

  function loop() {
    raf = requestAnimationFrame(loop)
    draw(performance.now() / 1000, false)
  }

  function sync() {
    cancelAnimationFrame(raf)
    raf = 0
    if (reduced) draw(0, true)
    else loop()
  }

  function resize() {
    const w = host.clientWidth || 96
    const h = host.clientHeight || 96
    const compact = w < 160
    camera.aspect = w / h
    camera.position.set(0, compact ? 5.2 : 4.4, compact ? 10.6 : 11.4)
    camera.lookAt(0, 0, 0)
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
    if (reduced) draw(0, true)
  }

  const observer = new ResizeObserver(resize)
  observer.observe(host)
  resize()
  sync()

  return {
    setMode(next: LatticeMode) {
      mode = next
      if (reduced) draw(0, true)
    },
    setReducedMotion(next: boolean) {
      reduced = next
      sync()
    },
    dispose() {
      cancelAnimationFrame(raf)
      observer.disconnect()
      cubeGeo.dispose()
      cubeMat.dispose()
      plinthGeo.dispose()
      plinthMat.dispose()
      mesh.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    },
  }
}
