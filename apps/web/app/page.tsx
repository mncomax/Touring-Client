export default function HomePage() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center p-8">
      <div className="max-w-2xl text-center space-y-6">
        <div className="inline-block px-3 py-1 rounded-full bg-accent-muted/40 text-accent text-xs font-medium tracking-wide uppercase">
          v0.1.0 – Wave 0 Scaffold
        </div>
        <h1 className="text-5xl font-bold tracking-tight">
          Touring <span className="text-accent">Client</span>
        </h1>
        <p className="text-text-secondary text-lg">
          KI-gestützte Tour-Planungs-Software für Artist-Touring in der DACH-Region.
        </p>
        <p className="text-text-muted text-sm">
          Setup läuft. Backend, Auth, Map und Solver folgen in Wave 1–3.
        </p>
      </div>
    </main>
  );
}
