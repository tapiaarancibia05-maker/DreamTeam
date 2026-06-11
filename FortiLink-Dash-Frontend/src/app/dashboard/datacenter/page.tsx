'use client';

import { RouteGuard } from '@/components/auth/route-guard';
import { TopologyView } from '@/components/datacenter/topology-view';

export default function DataCenterPage() {
  return (
    <RouteGuard permission={['datacenter:view', 'dashboard:view']}>
      <div className="p-6 md:p-8">
        <TopologyView />
      </div>
    </RouteGuard>
  );
}
