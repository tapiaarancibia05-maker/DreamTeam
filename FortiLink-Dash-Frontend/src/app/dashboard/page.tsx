import DashboardContent from '@/components/dashboard/dashboard-content';
import { RouteGuard } from '@/components/auth/route-guard';

/** Panel FortiGate (interfaces, clientes LAN). */
export default function DashboardPage() {
  return (
    <RouteGuard permission="dashboard:view">
      <DashboardContent />
    </RouteGuard>
  );
}
