import Dashboard from "../components/Dashboard";

export default function DashboardPage() {
  return (
    <main className="mx-auto max-w-7xl p-4 md:p-8">
      <header className="mb-6">
        <h1 className="text-3xl font-bold">Network Observability Platform</h1>
        <p className="text-sm text-gray-600">Distributed uptime, latency, and packet loss monitoring</p>
      </header>
      <Dashboard />
    </main>
  );
}
