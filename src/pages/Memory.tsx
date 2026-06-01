import { motion } from "motion/react";
import { MemoryBrowser } from "@/components/dashboard/MemoryBrowser";

export default function Memory() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="flex flex-col gap-4"
    >
      <h1 className="text-lg font-medium text-white/80">Memory</h1>
      <MemoryBrowser />
    </motion.div>
  );
}
