import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Layout from '@/components/Layout';
import Upload from '@/pages/Upload';
import Analyze from '@/pages/Analyze';
import Charts from '@/pages/Charts';
import Report from '@/pages/Report';

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/upload" replace />} />
          <Route path="upload" element={<Upload />} />
          <Route path="analyze" element={<Analyze />} />
          <Route path="charts" element={<Charts />} />
          <Route path="report" element={<Report />} />
        </Route>
      </Routes>
    </Router>
  );
}
