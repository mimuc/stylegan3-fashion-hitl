import React, { useState, useEffect } from 'react';
import './umap.css';
const UmapVisualization = () => {
    const [umapData, setUmapData] = useState({
        image: null,
        status: 'loading',
        message: 'Lade UMAP-Visualisierung...'
    });

    useEffect(() => {
        fetch("https://genfashioneeg.medien.ifi.lmu.de:50010/api/umap")
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! Status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                setUmapData({
                    image: data.image,
                    status: data.status,
                    message: data.message,
                    path: data.path,
                    cached: data.cached
                });
            })
            .catch(error => {
                console.error("Fehler beim Laden der UMAP-Visualisierung:", error);
                setUmapData({
                    image: null,
                    status: 'error',
                    message: `Fehler beim Laden: ${error.message}`
                });
            });
    }, []);

    return (
        <div className="umap-container" style={{
            padding: '2rem',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center'
        }}>
            <h2>Latent Space Visualisierung</h2>

            {umapData.status === 'loading' && (
                <div>
                    <p>{umapData.message}</p>
                    <div className="loading-spinner"></div>
                </div>
            )}

            {umapData.status === 'error' && (
                <div style={{ color: 'red' }}>
                    <p>{umapData.message}</p>
                    <button
                        onClick={() => window.location.reload()}
                        style={{
                            padding: '0.5rem 1rem',
                            backgroundColor: '#f0f0f0',
                            border: '1px solid #ccc',
                            borderRadius: '4px',
                            cursor: 'pointer'
                        }}
                    >
                        Erneut versuchen
                    </button>
                </div>
            )}

            {umapData.status === 'success' && (
                <div>
                    <p>{umapData.message}</p>
                    {umapData.cached && <p><small>(aus dem Cache geladen)</small></p>}
                    <div style={{
                        margin: '1rem 0',
                        border: '1px solid #ccc',
                        borderRadius: '4px',
                        overflow: 'hidden',
                        maxWidth: '100%'
                    }}>
                        <img
                            src={umapData.image}
                            alt="UMAP-Visualisierung des Latent Space"
                            style={{ width: '100%', height: 'auto' }}
                        />
                    </div>
                    <p><small>Diese Visualisierung zeigt die Struktur des latenten Raums des StyleGAN3-Modells.</small></p>
                </div>
            )}

            <div style={{ marginTop: '2rem' }}>
                <h3>Was ist UMAP?</h3>
                <p>
                    UMAP (Uniform Manifold Approximation and Projection) ist eine Technik zur Dimensionsreduktion,
                    die hochdimensionale Daten in einer niedrigdimensionalen Darstellung visualisiert.
                    In diesem Fall werden die 512-dimensionalen latenten Vektoren des StyleGAN3-Modells
                    auf 2 Dimensionen reduziert, um ihre Struktur sichtbar zu machen.
                </p>
            </div>
        </div>
    );
};

export default UmapVisualization;