import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./hooks/useAuth";
import { LoginPage } from "./pages/Auth/LoginPage";
import { RegisterPage } from "./pages/Auth/RegisterPage";
import { CalendarPage } from "./pages/Calendar/CalendarPage";
import { DashboardPage } from "./pages/Dashboard/DashboardPage";
import { LifeAreasPage } from "./pages/LifeAreas/LifeAreasPage";
import { ModulePlaceholder } from "./pages/ModulePlaceholder";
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
        path="/insights"
        element={
          <ProtectedLayout>
            <ModulePlaceholder
              phase="Phase 5"
              title="Insights"
              summary="Decision-focused analytics grounded in your real activity—no vanity productivity scores."
              highlights={[
                "Daily, weekly, and monthly completion trends",
                "Planned vs. actual duration calibration",
                "Frequently postponed tasks and conflict hotspots",
                "Structured weekly review summary",
              ]}
            />
          </ProtectedLayout>
        }
      />
      <Route
        path="/copilot"
        element={
          <ProtectedLayout>
            <ModulePlaceholder
              phase="Phase 4"
              title="AI Copilot"
              summary="A context-aware assistant powered by a configurable LLM provider that explains its reasoning and asks before changing anything."
              highlights={[
                "Natural-language task creation and goal breakdown",
                "Replanning requests routed through the Adaptive Engine",
                "Proposal review cards with Approve / Reject / Modify controls",
                "Inspectable and deletable conversational memory",
              ]}
            />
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
