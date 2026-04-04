import { createBrowserRouter } from "react-router-dom";

import { AppShellLayout } from "@/app/layouts/AppShellLayout";
import { AuthLayout } from "@/app/layouts/AuthLayout";
import { NotFoundRoute } from "@/app/routes/NotFoundRoute";
import { LoginPage } from "@/pages/LoginPage";
import { NewTaskPage } from "@/pages/NewTaskPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { TaskDetailPage } from "@/pages/TaskDetailPage";
import { TasksPage } from "@/pages/TasksPage";

export const router = createBrowserRouter([
  {
    element: <AuthLayout />,
    children: [
      {
        path: "/login",
        element: <LoginPage />,
      },
      {
        path: "/register",
        element: <RegisterPage />,
      },
    ],
  },
  {
    element: <AppShellLayout />,
    children: [
      {
        path: "/",
        element: <TasksPage />,
      },
      {
        path: "/new",
        element: <NewTaskPage />,
      },
      {
        path: "/task/:taskId",
        element: <TaskDetailPage />,
      },
    ],
  },
  {
    path: "*",
    element: <NotFoundRoute />,
  },
]);
