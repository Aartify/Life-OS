import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./hooks/useAuth";
import { AdaptivePage } from "./pages/Adaptive/AdaptivePage";
import { LoginPage } from "./pages/Auth/LoginPage";
import { RegisterPage } from "./pages/Auth/RegisterPage";
import { CalendarPage } from "./pages/Calendar/CalendarPage";
import { CopilotPage } from "./pages/Copilot/CopilotPage";
import { DashboardPage } from "./pages/Dashboard/DashboardPage";
import { InsightsPage } from "./pages/Insights/InsightsPage";
import { LifeAreasPage } from "./pages/LifeAreas/LifeAreasPage";
import { ProjectsPage } from "./pages/Projects/ProjectsPage";
import { SettingsPage } from "./pages/Settings/SettingsPage";
import { TasksPage } from "./pages/Tasks/TasksPage";

function ProtectedLayout({ children }: { children: React.ReactNode }) {
  return (
    <ProtectedRoute>
      <Layout>{children}</Layout>
    </ProtectedRoute>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route
        path="/"
        element={
          <ProtectedLayout>
            <DashboardPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/calendar"
        element={
          <ProtectedLayout>
            <CalendarPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/tasks"
        element={
          <ProtectedLayout>
            <TasksPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/projects"
        element={
          <ProtectedLayout>
            <ProjectsPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/life-areas"
        element={
          <ProtectedLayout>
            <LifeAreasPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/adaptive"
        element={
          <ProtectedLayout>
            <AdaptivePage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/insights"
        element={
          <ProtectedLayout>
            <InsightsPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/copilot"
        element={
          <ProtectedLayout>
            <CopilotPage />
          </ProtectedLayout>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedLayout>
            <SettingsPage />
          </ProtectedLayout>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
