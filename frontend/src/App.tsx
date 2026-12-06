import { lazy, Suspense } from "react";
import { Routes, Route } from "react-router-dom";
import MainLayout from "./components/layouts/MainLayout";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const DataInput = lazy(() => import("./pages/DataInput"));
const Optimization = lazy(() => import("./pages/Optimization"));

export default function App() {
  return (
    <Suspense
      fallback={
        <div role="status" className="p-6 text-sm text-slate-500">
          Loading page…
        </div>
      }
    >
      <Routes>
        <Route element={<MainLayout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/data-input" element={<DataInput />} />
          <Route path="/optimization" element={<Optimization />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
