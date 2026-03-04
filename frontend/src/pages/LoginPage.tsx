import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";

import { login } from "../services/api";

export default function LoginPage() {
  const nav = useNavigate();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState("");

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await login(username, password);
      localStorage.setItem("auth_token", res.access_token);
      localStorage.setItem("auth_role", res.role);
      nav("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <form onSubmit={onSubmit} className="w-full max-w-md rounded-xl bg-panel p-6 shadow">
        <h1 className="mb-4 text-2xl font-bold">Sign In</h1>
        <div className="mb-3">
          <label className="mb-1 block text-sm">Username</label>
          <input className="w-full rounded border p-2" value={username} onChange={(e) => setUsername(e.target.value)} />
        </div>
        <div className="mb-3">
          <label className="mb-1 block text-sm">Password</label>
          <input type="password" className="w-full rounded border p-2" value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <p className="mb-3 text-sm text-bad">{error}</p>}
        <button className="w-full rounded bg-sky-700 py-2 text-white" type="submit">
          Login
        </button>
      </form>
    </main>
  );
}
