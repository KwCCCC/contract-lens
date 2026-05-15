import { createBrowserRouter, type RouteObject } from "react-router-dom";

import { AppShell } from "@/components/layout/AppShell";
import { NotFoundPage } from "@/components/layout/NotFoundPage";
import { AdminPage } from "@/features/admin/AdminPage";
import { AnalyzePage } from "@/features/analyze/AnalyzePage";
import { LandingPage } from "@/features/landing/LandingPage";
import { ProductPage } from "@/features/product/ProductPage";
import { ReportPage } from "@/features/report/ReportPage";
import { Sample4BShowcasePage } from "@/features/report/showcase/Sample4BShowcasePage";

export const routes: RouteObject[] = [
  {
    path: "/",
    element: <AppShell />,
    children: [
      { index: true, element: <LandingPage /> },
      { path: "product", element: <ProductPage /> },
      { path: "analyze/:jobId", element: <AnalyzePage /> },
      { path: "report/:reportId", element: <ReportPage /> },
      { path: "showcase/sample-4-B", element: <Sample4BShowcasePage /> },
      { path: "admin", element: <AdminPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
];

export const router = createBrowserRouter(routes);
