import React from "react";
import {
    Chart as ChartJS,
    CategoryScale,
    LinearScale,
    BarElement,
    Title,
    Tooltip,
    Legend
} from "chart.js";
import { Bar } from "react-chartjs-2";

ChartJS.register(
    CategoryScale,
    LinearScale,
    BarElement,
    Title,
    Tooltip,
    Legend
);

export default function PerformanceChart({ metricsData }) {
    if (!metricsData || metricsData.length === 0) {
        return <p style={{ color: "#aaa" }}>No performance data available. Please run an optimization.</p>;
    }

    const labels = metricsData.map(d => `Truck ${d.truck_id}`);

    const distanceData = metricsData.map(d => d.distance_km);
    const wasteData = metricsData.map(d => d.waste_collected_kg);
    // multiply tons/km by 1000 dynamically to show kg/km for better axis scale matching, or keep it separate
    const efficiencyData = metricsData.map(d => d.tonnage_per_km * 1000.0);

    const data = {
        labels,
        datasets: [
            {
                label: "Distance (km)",
                data: distanceData,
                backgroundColor: "rgba(54, 162, 235, 0.7)",
                borderColor: "rgba(54, 162, 235, 1)",
                borderWidth: 1,
                yAxisID: "y"
            },
            {
                label: "Waste (kg)",
                data: wasteData,
                backgroundColor: "rgba(255, 99, 132, 0.7)",
                borderColor: "rgba(255, 99, 132, 1)",
                borderWidth: 1,
                yAxisID: "y"
            },
            {
                label: "Efficiency (kg/km)",
                data: efficiencyData,
                backgroundColor: "rgba(75, 192, 192, 0.7)",
                borderColor: "rgba(75, 192, 192, 1)",
                borderWidth: 1,
                yAxisID: "y"
            }
        ]
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
            mode: "index",
            intersect: false,
        },
        plugins: {
            title: {
                display: true,
                text: "Fleet Performance Breakdown",
                color: "#ffffff",
                font: { size: 18 }
            },
            legend: {
                labels: { color: "#e2e8f0" }
            },
            tooltip: {
                titleColor: "#ffffff",
                bodyColor: "#e2e8f0"
            }
        },
        scales: {
            x: {
                ticks: { color: "#cbd5e1" },
                grid: { color: "rgba(255,255,255,0.1)" }
            },
            y: {
                type: "linear",
                display: true,
                position: "left",
                ticks: { color: "#cbd5e1" },
                grid: { color: "rgba(255,255,255,0.1)" }
            }
        }
    };

    return (
        <div style={{ width: "95%", height: "400px", margin: "0 auto" }}>
            <Bar data={data} options={options} />
        </div>
    );
}
