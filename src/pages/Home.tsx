import { motion } from "motion/react";
import { HeroBar } from "@/components/dashboard/HeroBar";
import { MicMonitor } from "@/components/dashboard/MicMonitor";
import { PipelineViz } from "@/components/dashboard/PipelineViz";
import { TaskFeed } from "@/components/dashboard/TaskFeed";
import { SessionChart } from "@/components/dashboard/SessionChart";

const fade = { initial: { opacity: 0, y: 12 }, animate: { opacity: 1, y: 0 } };

export default function Home() {
  return (
    <motion.div {...fade} transition={{ duration: 0.25 }} className="flex flex-col gap-4">
      <HeroBar />
      <MicMonitor />
      <PipelineViz />
      <div className="grid grid-cols-2 gap-4">
        <TaskFeed />
        <SessionChart />
      </div>
    </motion.div>
  );
}
