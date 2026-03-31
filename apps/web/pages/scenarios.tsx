'use client';

import { useEffect, useState } from 'react';

interface Scenario {
  id: number;
  slug: string;
  title: string;
  description: string;
  difficulty: string;
  estimated_minutes: number;
}

const ScenariosPage = () => {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchScenarios = async () => {
      try {
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL}/api/v1/scenarios`
        );
        if (!response.ok) throw new Error('Failed to fetch scenarios');
        const data = await response.json();
        setScenarios(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unknown error');
      } finally {
        setLoading(false);
      }
    };

    fetchScenarios();
  }, []);

  if (loading) {
    return <div className="text-white p-8">Loading scenarios...</div>;
  }

  if (error) {
    return <div className="text-red-500 p-8">Error: {error}</div>;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-white mb-8">Scenarios</h1>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {scenarios.map((scenario) => (
            <div
              key={scenario.id}
              className="bg-slate-800 rounded-lg p-6 hover:bg-slate-700 transition"
            >
              <h2 className="text-xl font-bold text-white mb-2">
                {scenario.title}
              </h2>
              <p className="text-slate-300 mb-4">{scenario.description}</p>
              <div className="flex justify-between items-center">
                <span className="text-sm text-slate-400">
                  {scenario.difficulty}
                </span>
                <span className="text-sm text-slate-400">
                  {scenario.estimated_minutes} min
                </span>
              </div>
              <button className="w-full mt-4 bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded transition">
                View Details
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default ScenariosPage;
