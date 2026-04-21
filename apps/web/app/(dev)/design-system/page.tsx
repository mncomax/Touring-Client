'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Table, TBody, THead, Th, Td, Tr } from '@/components/ui/table';
import { Tooltip } from '@/components/ui/tooltip';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Toaster } from '@/components/ui/toaster';
import { toast } from '@/components/ui/toast';
import { formatCurrency, formatDistance, formatDuration } from '@/lib/format';

const DEMO_VENUES = [
  { id: 1, name: 'Astra Kulturhaus', city: 'Berlin', capacity: 1500, deal: 'Garantie', status: 'Bestätigt' },
  { id: 2, name: 'Kantine am Berghain', city: 'Berlin', capacity: 400, deal: 'Door-Deal', status: 'Angefragt' },
  { id: 3, name: 'Conne Island', city: 'Leipzig', capacity: 800, deal: 'Versus', status: 'Entwurf' },
  { id: 4, name: 'Gruenspan', city: 'Hamburg', capacity: 700, deal: 'Garantie', status: 'Bestätigt' },
  { id: 5, name: 'Backstage Halle', city: 'München', capacity: 1200, deal: 'Co-Pro', status: 'Verhandlung' },
];

function Section({ title, description, children }: { title: string; description?: string; children: React.ReactNode }) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
        {description && <p className="text-sm text-text-secondary mt-1">{description}</p>}
      </div>
      <Separator />
      <div>{children}</div>
    </section>
  );
}

export default function DesignSystemPage() {
  const [dialogOpen, setDialogOpen] = useState(false);

  return (
    <div className="min-h-screen bg-bg-base text-text-primary">
      <div className="max-w-6xl mx-auto px-8 py-12 space-y-16">
        <header className="space-y-2">
          <Badge variant="accent">Internal / Dev-Only</Badge>
          <h1 className="text-4xl font-bold tracking-tight">Design-System</h1>
          <p className="text-text-secondary">
            Übersicht aller Base-Components des Touring-Clients. Nicht in der Sidebar verlinkt.
          </p>
        </header>

        <Section title="Buttons" description="Varianten: default (accent), secondary, ghost, danger. Größen: sm, md, lg, icon.">
          <div className="space-y-6">
            <div className="flex flex-wrap gap-3">
              <Button>Default</Button>
              <Button variant="secondary">Secondary</Button>
              <Button variant="ghost">Ghost</Button>
              <Button variant="danger">Danger</Button>
              <Button disabled>Disabled</Button>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button size="sm">Small</Button>
              <Button size="md">Medium</Button>
              <Button size="lg">Large</Button>
              <Button size="icon" aria-label="Icon-Button">★</Button>
            </div>
          </div>
        </Section>

        <Section title="Inputs" description="Text-Input, Textarea und Label (dark-themed).">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-3xl">
            <div className="space-y-2">
              <Label htmlFor="demo-venue">Venue-Name</Label>
              <Input id="demo-venue" placeholder="z.B. Astra Kulturhaus" />
            </div>
            <div className="space-y-2">
              <Label htmlFor="demo-email">E-Mail</Label>
              <Input id="demo-email" type="email" placeholder="name@beispiel.de" />
            </div>
            <div className="space-y-2 md:col-span-2">
              <Label htmlFor="demo-notes">Notizen</Label>
              <Textarea id="demo-notes" placeholder="Zusätzliche Infos zum Deal …" />
            </div>
          </div>
        </Section>

        <Section title="Cards" description="Container-Primitive für Dashboard-Widgets & Deal-Infos.">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader>
                <CardTitle>Nächste Show</CardTitle>
                <CardDescription>In 3 Tagen</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-semibold">Astra Kulturhaus</div>
                <div className="text-sm text-text-muted mt-1">Berlin · 20:30</div>
              </CardContent>
              <CardFooter>
                <Button size="sm" variant="secondary">Details</Button>
              </CardFooter>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Break-Even</CardTitle>
                <CardDescription>Herbsttour 2026</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-semibold text-success">{formatCurrency(4200)}</div>
                <div className="text-sm text-text-muted mt-1">pro Show im Schnitt</div>
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Gesamtdistanz</CardTitle>
                <CardDescription>Geplante Route</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-semibold">{formatDistance(3482000)}</div>
                <div className="text-sm text-text-muted mt-1">
                  Fahrtzeit: {formatDuration(36 * 3600 + 15 * 60)}
                </div>
              </CardContent>
            </Card>
          </div>
        </Section>

        <Section title="Badges" description="Farbcodierte Status-Labels.">
          <div className="flex flex-wrap gap-2">
            <Badge>Default</Badge>
            <Badge variant="accent">Accent</Badge>
            <Badge variant="success">Success</Badge>
            <Badge variant="warning">Warning</Badge>
            <Badge variant="danger">Danger</Badge>
            <Badge variant="info">Info</Badge>
          </div>
        </Section>

        <Section title="Table" description="Minimal-Table für Venue-Listen.">
          <Card className="overflow-hidden">
            <Table>
              <THead>
                <Tr>
                  <Th>Venue</Th>
                  <Th>Stadt</Th>
                  <Th>Kapazität</Th>
                  <Th>Deal-Typ</Th>
                  <Th>Status</Th>
                </Tr>
              </THead>
              <TBody>
                {DEMO_VENUES.map((venue) => (
                  <Tr key={venue.id}>
                    <Td className="font-medium">{venue.name}</Td>
                    <Td className="text-text-secondary">{venue.city}</Td>
                    <Td className="tabular-nums">{venue.capacity.toLocaleString('de-DE')}</Td>
                    <Td>{venue.deal}</Td>
                    <Td>
                      <Badge
                        variant={
                          venue.status === 'Bestätigt'
                            ? 'success'
                            : venue.status === 'Verhandlung'
                            ? 'warning'
                            : venue.status === 'Angefragt'
                            ? 'info'
                            : 'default'
                        }
                      >
                        {venue.status}
                      </Badge>
                    </Td>
                  </Tr>
                ))}
              </TBody>
            </Table>
          </Card>
        </Section>

        <Section title="Tabs">
          <Tabs defaultValue="uebersicht" className="max-w-xl">
            <TabsList>
              <TabsTrigger value="uebersicht">Übersicht</TabsTrigger>
              <TabsTrigger value="finanzen">Finanzen</TabsTrigger>
              <TabsTrigger value="logistik">Logistik</TabsTrigger>
            </TabsList>
            <TabsContent value="uebersicht">
              <Card>
                <CardContent className="pt-6">
                  <p className="text-sm text-text-secondary">
                    Allgemeine Tour-Infos, Shows, Dates.
                  </p>
                </CardContent>
              </Card>
            </TabsContent>
            <TabsContent value="finanzen">
              <Card>
                <CardContent className="pt-6">
                  <p className="text-sm text-text-secondary">
                    Break-Even, Fixkosten, Gagen. (Human-in-the-Loop)
                  </p>
                </CardContent>
              </Card>
            </TabsContent>
            <TabsContent value="logistik">
              <Card>
                <CardContent className="pt-6">
                  <p className="text-sm text-text-secondary">
                    Routing, Hotels, Lenk-/Ruhezeiten (EU 561/2006).
                  </p>
                </CardContent>
              </Card>
            </TabsContent>
          </Tabs>
        </Section>

        <Section title="Toasts" description="Benachrichtigungen über den globalen Zustand-Store.">
          <div className="flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => toast.show('Hinweis', 'Eine normale Nachricht.')}>
              Default-Toast
            </Button>
            <Button variant="secondary" onClick={() => toast.success('Gespeichert', 'Venue erfolgreich angelegt.')}>
              Success
            </Button>
            <Button variant="secondary" onClick={() => toast.info('Info', 'Solver läuft im Hintergrund.')}>
              Info
            </Button>
            <Button variant="secondary" onClick={() => toast.warning('Warnung', 'Radius-Klausel möglicherweise verletzt.')}>
              Warning
            </Button>
            <Button variant="danger" onClick={() => toast.error('Fehler', 'Backend nicht erreichbar.')}>
              Danger
            </Button>
          </div>
        </Section>

        <Section title="Dialog & Tooltip & Skeleton">
          <div className="flex flex-wrap items-center gap-4">
            <Button onClick={() => setDialogOpen(true)}>Dialog öffnen</Button>
            <Tooltip content="Das ist ein Tooltip">
              <Button variant="secondary">Hover me</Button>
            </Tooltip>
            <div className="flex flex-col gap-2">
              <Skeleton className="h-4 w-48" />
              <Skeleton className="h-4 w-32" />
              <Skeleton className="h-10 w-64" />
            </div>
          </div>
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Venue löschen</DialogTitle>
                <DialogDescription>
                  Diese Aktion kann nicht rückgängig gemacht werden. Alle zugehörigen Shows werden auf
                  Draft zurückgesetzt.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <Button variant="secondary" onClick={() => setDialogOpen(false)}>
                  Abbrechen
                </Button>
                <Button
                  variant="danger"
                  onClick={() => {
                    setDialogOpen(false);
                    toast.success('Venue gelöscht');
                  }}
                >
                  Löschen
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </Section>
      </div>
      <Toaster />
    </div>
  );
}
