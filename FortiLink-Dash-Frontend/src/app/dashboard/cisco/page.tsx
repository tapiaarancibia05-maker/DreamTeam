import CiscoDashboardContent from '@/components/cisco/cisco-dashboard-content';
import { RouteGuard } from '@/components/auth/route-guard';

export default function CiscoPage() {
  return (
    <RouteGuard permission={['cisco:view', 'dashboard:view']}>
      <CiscoDashboardContent />
    </RouteGuard>
  );
}
