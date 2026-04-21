import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface StatusCardProps {
  title: string;
  description: string;
  status: 'ok' | 'upcoming';
}

function StatusCard({ title, description, status }: StatusCardProps) {
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">{title}</CardTitle>
        {status === 'ok' ? (
          <Badge variant="success">OK</Badge>
        ) : (
          <Badge variant="warning">Folgt</Badge>
        )}
      </CardHeader>
      <CardContent>
        <p className="text-sm text-text-secondary">{description}</p>
      </CardContent>
    </Card>
  );
}

export default function HomePage() {
  return (
    <main className="min-h-screen flex flex-col items-center justify-center p-8">
      <div className="max-w-4xl w-full space-y-12">
        <div className="text-center space-y-6">
          <div className="inline-block px-3 py-1 rounded-full bg-accent-muted/40 text-accent text-xs font-medium tracking-wide uppercase">
            v0.1.0 – Wave 1e Design-System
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

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StatusCard
            title="Backend"
            description="FastAPI-Skeleton verfügbar, Health-Check grün."
            status="ok"
          />
          <StatusCard
            title="Auth"
            description="Supabase-Auth folgt in Wave 2a (Login, Session, RLS)."
            status="upcoming"
          />
          <StatusCard
            title="Solver"
            description="OR-Tools-Adapter folgt in Wave 3b (Routing, Constraints)."
            status="upcoming"
          />
        </div>
      </div>
    </main>
  );
}
