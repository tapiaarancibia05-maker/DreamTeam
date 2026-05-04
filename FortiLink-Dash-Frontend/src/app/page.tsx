import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Shield, Network, Activity, ArrowRight } from 'lucide-react';

export default function Home() {
  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6 text-center">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-primary/10 via-background to-background pointer-events-none" />
      
      <header className="mb-12 relative">
        <div className="flex items-center justify-center mb-4">
          <div className="p-3 bg-primary/20 rounded-xl border border-primary/30 mr-3">
            <Shield className="w-10 h-10 text-primary" />
          </div>
          <h1 className="text-4xl font-bold font-headline tracking-tight">
            FortiLink <span className="text-primary">Dash</span>
          </h1>
        </div>
        <p className="text-muted-foreground text-lg max-w-md mx-auto">
          Panel de gestión seguro y en tiempo real para su infraestructura FortiGate 50E.
        </p>
      </header>

      <main className="grid gap-8 max-w-4xl w-full grid-cols-1 md:grid-cols-2 mb-16 relative">
        <div className="bg-card p-8 rounded-2xl border border-border flex flex-col items-center">
          <div className="p-4 bg-accent/10 rounded-full mb-4">
            <Network className="w-8 h-8 text-accent" />
          </div>
          <h3 className="text-xl font-semibold mb-2">Estado en Vivo</h3>
          <p className="text-sm text-muted-foreground">Monitoree todas las interfaces físicas y lógicas con retroalimentación operativa en tiempo real.</p>
        </div>
        
        <div className="bg-card p-8 rounded-2xl border border-border flex flex-col items-center">
          <div className="p-4 bg-primary/10 rounded-full mb-4">
            <Activity className="w-8 h-8 text-primary" />
          </div>
          <h3 className="text-xl font-semibold mb-2">Control Activo</h3>
          <p className="text-sm text-muted-foreground">Administre de forma remota el estado de las interfaces directamente desde su panel web seguro.</p>
        </div>
      </main>

      <div className="relative">
        <Link href="/dashboard">
          <Button size="lg" className="h-14 px-10 text-lg rounded-full font-semibold shadow-lg shadow-primary/20 transition-all hover:scale-105 active:scale-95">
            Acceder al Panel
            <ArrowRight className="ml-2 w-5 h-5" />
          </Button>
        </Link>
      </div>

      <footer className="mt-24 text-muted-foreground text-xs">
        <p>© 2026 FortiLink Dash. Herramienta Profesional de Gestión de Red.</p>
      </footer>
    </div>
  );
}
