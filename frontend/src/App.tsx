import { Routes, Route } from "react-router-dom";
import MainLayout from "./components/layouts/MainLayout";
import Dashboard from "./pages/Dashboard";
import DataInput from "./pages/DataInput";
import Optimization from "./pages/Optimization";

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/data-input" element={<DataInput />} />
        <Route path="/optimization" element={<Optimization />} />
      </Route>
    </Routes>
  );
}
