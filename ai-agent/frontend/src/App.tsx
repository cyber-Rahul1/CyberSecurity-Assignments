import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MainLayout } from './layouts/MainLayout';
import { OverviewPage } from './pages/OverviewPage';
import { AgentConsolePage } from './pages/AgentConsolePage';
import { ModelStudioPage } from './pages/ModelStudioPage';
import { KnowledgeExplorerPage } from './pages/KnowledgeExplorerPage';
import { LabConsolePage } from './pages/LabConsolePage';
import { RunHistoryPage } from './pages/RunHistoryPage';
import { TrajectoryExplorerPage } from './pages/TrajectoryExplorerPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000,
      refetchOnWindowFocus: false,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<MainLayout />}>
            <Route index element={<OverviewPage />} />
            <Route path="agent" element={<AgentConsolePage />} />
            <Route path="model" element={<ModelStudioPage />} />
            <Route path="knowledge" element={<KnowledgeExplorerPage />} />
            <Route path="lab" element={<LabConsolePage />} />
            <Route path="runs" element={<RunHistoryPage />} />
            <Route path="trajectories" element={<TrajectoryExplorerPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;
