import { MainLayout } from "./layouts/MainLayout";
import { HomePage } from "./pages/HomePage";

/**
 * Root application component.
 */
export default function App() {
  return (
    <MainLayout>
      <HomePage />
    </MainLayout>
  );
}
