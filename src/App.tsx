import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import { Toaster } from "sonner";
import { useEffect } from "react";
import Home from "./pages/Home";
import Tasks from "./pages/Tasks";
import Memory from "./pages/Memory";
import Settings from "./pages/Settings";
import { AppLayout } from "./components/layout/AppLayout";
import { useWebSocket } from "./lib/websocket";

export default function App() {
  const connect = useWebSocket((s) => s.connect);

  useEffect(() => {
    connect();
  }, [connect]);

  return (
    <BrowserRouter>
      <Toaster position="bottom-right" theme="dark" />
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Home />} />
          <Route path="tasks" element={<Tasks />} />
          <Route path="memory" element={<Memory />} />
          <Route path="settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
