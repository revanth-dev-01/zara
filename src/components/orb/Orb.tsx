import { useRef, useMemo } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";
import { useOrbStore, OrbState } from "@/store/orbStore";

// Per-state config
const STATE_CONFIG: Record<OrbState, { color: string; emissive: string; speed: number; displacement: number; opacity: number }> = {
  idle:      { color: "#3a4a6b", emissive: "#1a2a4b", speed: 0.3,  displacement: 0.05, opacity: 0.6 },
  listening: { color: "#00cfff", emissive: "#0077aa", speed: 1.2,  displacement: 0.18, opacity: 1.0 },
  thinking:  { color: "#f5a623", emissive: "#a06010", speed: 0.5,  displacement: 0.08, opacity: 0.9 },
  speaking:  { color: "#c084fc", emissive: "#7c3aed", speed: 2.0,  displacement: 0.22, opacity: 1.0 },
};

const vertexShader = /* glsl */ `
  uniform float uTime;
  uniform float uAmplitude;
  uniform float uDisplacement;

  // Simple pseudo-noise
  float noise(vec3 p) {
    return sin(p.x * 3.1 + uTime) * cos(p.y * 2.7 + uTime * 0.8) * sin(p.z * 3.5 + uTime * 1.2);
  }

  void main() {
    vec3 pos = position;
    float n = noise(pos * 1.5) * uDisplacement;
    n += uAmplitude * noise(pos * 4.0) * 0.3;
    pos += normal * n;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
  }
`;

const fragmentShader = /* glsl */ `
  uniform vec3 uColor;
  uniform vec3 uEmissive;
  uniform float uOpacity;

  void main() {
    gl_FragColor = vec4(uColor + uEmissive * 0.4, uOpacity);
  }
`;

export function Orb() {
  const meshRef = useRef<THREE.Mesh>(null);
  const { state, amplitude } = useOrbStore();
  const cfg = STATE_CONFIG[state];

  const uniforms = useMemo(
    () => ({
      uTime: { value: 0 },
      uAmplitude: { value: 0 },
      uDisplacement: { value: cfg.displacement },
      uColor: { value: new THREE.Color(cfg.color) },
      uEmissive: { value: new THREE.Color(cfg.emissive) },
      uOpacity: { value: cfg.opacity },
    }),
    [] // created once, updated in useFrame
  );

  useFrame((_, delta) => {
    uniforms.uTime.value += delta * cfg.speed;
    uniforms.uAmplitude.value = amplitude;
    uniforms.uDisplacement.value = cfg.displacement;
    uniforms.uColor.value.set(cfg.color);
    uniforms.uEmissive.value.set(cfg.emissive);
    uniforms.uOpacity.value = cfg.opacity;
  });

  return (
    <mesh ref={meshRef}>
      <icosahedronGeometry args={[1, 5]} />
      <shaderMaterial
        vertexShader={vertexShader}
        fragmentShader={fragmentShader}
        uniforms={uniforms}
        transparent
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}
