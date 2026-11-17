import "@/App.css";
import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider } from "@/lib/auth";
import ProtectedRoute from "@/components/ProtectedRoute";
import CookieBanner from "@/components/CookieBanner";
import Tracking from "@/components/Tracking";
import RootPage from "@/pages/RootPage";

const Home = lazy(() => import("@/pages/Home"));
const Dashboard = lazy(() => import("@/pages/Dashboard"));
const Login = lazy(() => import("@/pages/Login"));
const Acchiappo = lazy(() => import("@/pages/Acchiappo"));
const CookiePolicy = lazy(() => import("@/pages/CookiePolicy"));
const PrivacyPolicy = lazy(() => import("@/pages/PrivacyPolicy"));
const AuthCallback = lazy(() => import("@/components/AuthCallback"));

const Fallback = () => (
  <div className="min-h-screen bg-white flex items-center justify-center" aria-busy="true">
    <div className="h-6 w-6 rounded-full border-2 border-slate-200 border-t-blue-700 animate-spin" />
  </div>
);

function AppRouter() {
  const location = useLocation();
  if (location.hash?.includes("session_id=")) return <AuthCallback />;
  return (
    <Routes>
      <Route path="/" element={<RootPage />} />
      <Route path="/leadders" element={<Home />} />
      <Route path="/prestito" element={<Acchiappo />} />
      <Route path="/cookie-policy" element={<CookiePolicy />} />
      <Route path="/privacy" element={<PrivacyPolicy />} />
      <Route path="/login" element={<Login />} />
      <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
    </Routes>
  );
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <Suspense fallback={<Fallback />}>
            <AppRouter />
          </Suspense>
          <CookieBanner />
          <Tracking />
        </AuthProvider>
      </BrowserRouter>
      <Toaster richColors position="top-center" />
    </div>
  );
}

export default App;
