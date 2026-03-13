import { Routes, Route } from "react-router-dom";
import NavBar from "./components/NavBar";
import Opportunities from "./pages/Opportunities";
import OddsFeed from "./pages/OddsFeed";
import Promos from "./pages/Promos";
import History from "./pages/History";

export default function App() {
  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-7xl mx-auto px-4 py-6">
        <Routes>
          <Route path="/" element={<Opportunities />} />
          <Route path="/odds" element={<OddsFeed />} />
          <Route path="/promos" element={<Promos />} />
          <Route path="/history" element={<History />} />
        </Routes>
      </main>
    </div>
  );
}
