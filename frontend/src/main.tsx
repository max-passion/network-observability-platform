import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "./index.css";
import DashboardPage from "./pages/DashboardPage";
import HostDetailPage from "./pages/HostDetailPage";
import LoginPage from "./pages/LoginPage";

function RequireAuth({ children }: { children: React.ReactElement }) {
  const token = localStorage.getItem("auth_token");
  if (!token) return <Navigate to="/login" />;
  return children;
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <RequireAuth>
              <DashboardPage />
            </RequireAuth>
          }
        />
        <Route
          path="/hosts/:hostId"
          element={
            <RequireAuth>
              <HostDetailPage />
            </RequireAuth>
          }
        />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
);

