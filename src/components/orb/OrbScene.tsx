import { Canvas } from "@react-three/fiber";
import { Bloom, EffectComposer } from "@react-three/postprocessing";
import { Orb } from "./Orb";

export function OrbScene({ size = 280 }: { size?: number }) {
  return (
    <Canvas
      style={{ width: size, height: size, background: "transparent" }}
      camera={{ position: [0, 0, 2.8], fov: 45 }}
      gl={{ alpha: true, antialias: true }}
    >
      <ambientLight intensity={0.2} />
      <pointLight position={[2, 2, 2]} intensity={1} />
      <Orb />
      <EffectComposer>
        <Bloom luminanceThreshold={0.2} luminanceSmoothing={0.9} intensity={0.8} />
      </EffectComposer>
    </Canvas>
  );
}
