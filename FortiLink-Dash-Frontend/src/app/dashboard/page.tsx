import { SidebarProvider, SidebarInset } from '@/components/ui/sidebar';
import DashboardContent from '@/components/dashboard/dashboard-content';

export default function DashboardPage() {
  return (
    <SidebarProvider>
      <div className="flex min-h-screen w-full bg-background overflow-hidden">
        <SidebarInset className="flex-1 flex flex-col min-w-0">
          <DashboardContent />
        </SidebarInset>
      </div>
    </SidebarProvider>
  );
}