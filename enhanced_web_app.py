"""
Enhanced Web Interface with Matrix Verification Integration
Combines the original ASP system with matrix-based verification
"""

from flask import Flask, request, jsonify, render_template_string
import logging
import json
from integrated_pipeline import UnifiedProductionAssistant
from correct_pipeline_architecture import CorrectProductionAssistant

logger = logging.getLogger(__name__)

class EnhancedWebInterface:
    """Enhanced web interface with matrix verification integration"""
    
    def __init__(self):
        """Initialize the enhanced web interface"""
        try:
            # Initialize both old and new pipeline architectures
            self.unified_assistant = UnifiedProductionAssistant()
            self.correct_assistant = CorrectProductionAssistant()
            self.app = Flask(__name__)
            self.setup_routes()
            logger.info("Enhanced web interface initialized successfully with both pipeline architectures")
        except Exception as e:
            logger.error(f"Failed to initialize enhanced web interface: {e}")
            raise
    
    def setup_routes(self):
        """Setup Flask routes for the enhanced interface"""
        
        @self.app.route('/')
        def index():
            return render_template_string(self.get_enhanced_template())
        
        @self.app.route('/api/search', methods=['POST'])
        def intelligent_search():
            """New endpoint for integrated similarity search + matrix verification"""
            try:
                data = request.json
                query = data.get('query', '').strip()
                top_k = data.get('top_k', 10)
                min_confidence = data.get('min_confidence', 0.7)
                use_asp = data.get('use_asp_solver', True)
                
                if not query:
                    return jsonify({
                        'success': False,
                        'error': 'Query cannot be empty'
                    }), 400
                
                # Process through integrated pipeline
                result = self.unified_assistant.process_query(
                    query=query,
                    top_k=top_k,
                    use_asp_solver=use_asp,
                    min_matrix_confidence=min_confidence
                )
                
                # Generate comprehensive report
                report = self.unified_assistant.generate_comprehensive_report(result)
                
                return jsonify({
                    'success': True,
                    'query': result.query,
                    'confidence_score': result.confidence_score,
                    'verified_components': result.matrix_verified_components,
                    'final_recommendation': result.final_recommendation,
                    'verification_report': result.verification_report,
                    'asp_solutions_count': len(result.asp_solutions),
                    'comprehensive_report': report,
                    'pipeline_method': 'integrated'
                })
                
            except Exception as e:
                logger.error(f"Search error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/search_correct', methods=['POST'])
        def correct_architecture_search():
            """NEW: Correct architecture endpoint - AI-MAC → ASP Verification → Confidence Output"""
            try:
                data = request.json
                query = data.get('query', '').strip()
                top_k = data.get('top_k', 10)
                
                if not query:
                    return jsonify({
                        'success': False,
                        'error': 'Query cannot be empty'
                    }), 400
                
                # Process through CORRECT pipeline architecture
                result = self.correct_assistant.process_query_correct_flow(
                    query=query,
                    top_k=top_k
                )
                
                return jsonify({
                    'success': True,
                    'query': result.query,
                    'architecture': 'AI-MAC → ASP Verification → Confidence Output',
                    'ai_mac_recommendations_count': len(result.ai_mac_recommendations),
                    'asp_verified_count': len(result.final_verified_components),
                    'verification_rate': result.verification_report['verification_rate'],
                    'average_confidence': result.verification_report['average_confidence'],
                    'max_confidence': result.verification_report['max_confidence'],
                    'final_components': [
                        {
                            'id': comp['id'],
                            'name': comp['name'],
                            'final_confidence': comp['final_confidence'],
                            'ai_mac_score': comp['similarity_score'],
                            'asp_confidence': comp['asp_confidence'],
                            'verification_status': comp['verification_status']
                        }
                        for comp in result.final_verified_components
                    ],
                    'verification_report': result.verification_report,
                    'pipeline_method': 'correct_architecture'
                })
                
            except Exception as e:
                logger.error(f"Correct architecture search error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/verify', methods=['POST'])
        def verify_components():
            """Endpoint to verify specific components against processes"""
            try:
                data = request.json
                components = data.get('components', [])
                processes = data.get('processes', [])
                
                if not components or not processes:
                    return jsonify({
                        'success': False,
                        'error': 'Components and processes are required'
                    }), 400
                
                # Run matrix verification
                verification_results = self.unified_assistant.matrix_verifier.batch_verify_recommendations(
                    components, processes
                )
                
                verification_report = self.unified_assistant.matrix_verifier.generate_verification_report(
                    verification_results
                )
                
                return jsonify({
                    'success': True,
                    'verification_results': verification_report,
                    'matrix_applied': True
                })
                
            except Exception as e:
                logger.error(f"Verification error: {e}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/matrix-info')
        def get_matrix_info():
            """Get information about the matching matrix"""
            try:
                return jsonify({
                    'success': True,
                    'process_mapping': self.unified_assistant.matrix_verifier.process_mapping,
                    'modular_elements_count': len(self.unified_assistant.matrix_verifier.modular_element_mapping),
                    'processes_count': len(self.unified_assistant.matrix_verifier.process_mapping),
                    'matrix_loaded': True
                })
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        # Legacy endpoints for backward compatibility
        @self.app.route('/api/configure', methods=['POST'])
        def configure():
            """Legacy ASP-only configuration endpoint"""
            try:
                data = request.json
                requirements = self.unified_assistant.asp_assistant._extract_user_requirement_from_data(data)
                solutions = self.unified_assistant.asp_assistant.solve_configuration(requirements)
                recommendations = self.unified_assistant.asp_assistant.recommend_configuration(solutions)
                
                return jsonify({
                    'success': True,
                    'solutions': recommendations[:5],
                    'total_found': len(solutions),
                    'message': f'Found {len(solutions)} valid configurations (ASP only)',
                    'pipeline_method': 'asp_only'
                })
                
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
    
    def get_enhanced_template(self):
        """Return enhanced HTML template with matrix verification features"""
        return """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Enhanced DEHN Production Assistant - Matrix Verification</title>
            <style>
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                
                body { 
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                    margin: 0; 
                    padding: 20px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                }
                
                .container {
                    max-width: 1200px;
                    margin: 0 auto;
                    background: rgba(255, 255, 255, 0.95);
                    border-radius: 20px;
                    padding: 40px;
                    box-shadow: 0 20px 40px rgba(0,0,0,0.1);
                }
                
                .header { 
                    text-align: center; 
                    color: #2c3e50; 
                    border-bottom: 3px solid #3498db; 
                    padding-bottom: 20px; 
                    margin-bottom: 30px;
                }
                
                .header h1 {
                    font-size: 2.5em;
                    margin-bottom: 10px;
                    color: #2c3e50;
                }
                
                .header .subtitle {
                    font-size: 1.2em;
                    color: #7f8c8d;
                    margin-bottom: 10px;
                }
                
                .pipeline-info {
                    background: #e8f5e8;
                    border-left: 4px solid #27ae60;
                    padding: 15px;
                    margin-bottom: 20px;
                    border-radius: 5px;
                }
                
                .search-section {
                    background: #f8f9fa;
                    padding: 25px;
                    border-radius: 15px;
                    margin-bottom: 30px;
                }
                
                .form-group {
                    margin-bottom: 20px;
                }
                
                label {
                    display: block;
                    margin-bottom: 8px;
                    font-weight: 600;
                    color: #2c3e50;
                }
                
                input[type="text"], textarea, select {
                    width: 100%;
                    padding: 12px;
                    border: 2px solid #ddd;
                    border-radius: 8px;
                    font-size: 16px;
                    transition: border-color 0.3s;
                }
                
                input[type="text"]:focus, textarea:focus, select:focus {
                    outline: none;
                    border-color: #3498db;
                }
                
                .search-controls {
                    display: grid;
                    grid-template-columns: 1fr auto auto;
                    gap: 15px;
                    align-items: end;
                }
                
                .btn {
                    background: linear-gradient(45deg, #3498db, #2980b9);
                    color: white;
                    padding: 12px 25px;
                    border: none;
                    border-radius: 8px;
                    cursor: pointer;
                    font-size: 16px;
                    font-weight: 600;
                    transition: all 0.3s;
                }
                
                .btn:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 5px 15px rgba(52, 152, 219, 0.4);
                }
                
                .btn-secondary {
                    background: linear-gradient(45deg, #95a5a6, #7f8c8d);
                }
                
                .results-section {
                    margin-top: 30px;
                }
                
                .loading {
                    text-align: center;
                    color: #3498db;
                    font-size: 18px;
                    margin: 20px 0;
                }
                
                .verification-badge {
                    display: inline-block;
                    background: #27ae60;
                    color: white;
                    padding: 4px 8px;
                    border-radius: 12px;
                    font-size: 0.8em;
                    font-weight: 600;
                    margin-left: 10px;
                }
                
                .verification-badge.failed {
                    background: #e74c3c;
                }
                
                .confidence-bar {
                    width: 100%;
                    height: 8px;
                    background: #ecf0f1;
                    border-radius: 4px;
                    overflow: hidden;
                    margin: 5px 0;
                }
                
                .confidence-fill {
                    height: 100%;
                    background: linear-gradient(90deg, #e74c3c 0%, #f39c12 50%, #27ae60 100%);
                    transition: width 0.3s;
                }
                
                .component-card {
                    background: white;
                    border: 1px solid #ddd;
                    border-radius: 10px;
                    padding: 20px;
                    margin-bottom: 15px;
                    box-shadow: 0 2px 5px rgba(0,0,0,0.1);
                }
                
                .component-header {
                    display: flex;
                    justify-content: between;
                    align-items: center;
                    margin-bottom: 10px;
                }
                
                .component-title {
                    font-size: 1.2em;
                    font-weight: 600;
                    color: #2c3e50;
                }
                
                .component-meta {
                    font-size: 0.9em;
                    color: #7f8c8d;
                    margin-bottom: 10px;
                }
                
                .process-tags {
                    margin-top: 10px;
                }
                
                .process-tag {
                    display: inline-block;
                    background: #3498db;
                    color: white;
                    padding: 4px 8px;
                    border-radius: 12px;
                    font-size: 0.8em;
                    margin-right: 5px;
                    margin-bottom: 5px;
                }
                
                .report-section {
                    background: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-radius: 10px;
                    padding: 20px;
                    margin-top: 20px;
                    white-space: pre-wrap;
                    font-family: 'Courier New', monospace;
                    font-size: 0.9em;
                }
                
                .stats-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 15px;
                    margin: 20px 0;
                }
                
                .stat-card {
                    background: white;
                    padding: 15px;
                    border-radius: 8px;
                    text-align: center;
                    border-left: 4px solid #3498db;
                }
                
                .stat-value {
                    font-size: 2em;
                    font-weight: 600;
                    color: #2c3e50;
                }
                
                .stat-label {
                    color: #7f8c8d;
                    font-size: 0.9em;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🏭 Enhanced DEHN Production Assistant</h1>
                    <div class="subtitle">Matrix Verification + Similarity Search + ASP Solving</div>
                </div>
                
                <div class="pipeline-info">
                    <strong>🔧 Integrated Pipeline Active:</strong>
                    <ul>
                        <li>✅ Similarity Search (AI-MAC Hybrid Retrieval)</li>
                        <li>✅ Matrix Verification (Constraint Validation)</li>
                        <li>✅ ASP Configuration Solving</li>
                        <li>✅ Unified Recommendation Engine</li>
                    </ul>
                </div>
                
                <div class="search-section">
                    <h2>🔍 Intelligent Component Search</h2>
                    <form id="searchForm">
                        <div class="form-group">
                            <label for="query">Describe your production equipment needs:</label>
                            <textarea id="query" rows="3" placeholder="e.g., 'KUKA robot for automated labeling with vision guidance and quality testing'"></textarea>
                        </div>
                        
                        <div class="search-controls">
                            <div class="form-group">
                                <label for="confidence">Min. Matrix Confidence:</label>
                                <select id="confidence">
                                    <option value="0.5">50% - Permissive</option>
                                    <option value="0.7" selected>70% - Balanced</option>
                                    <option value="0.9">90% - Strict</option>
                                </select>
                            </div>
                            
                            <button type="submit" class="btn">🚀 Search & Verify</button>
                            <button type="button" class="btn btn-success" onclick="searchCorrectArchitecture()">✨ AI-MAC → ASP Pipeline</button>
                            <button type="button" class="btn btn-secondary" onclick="getMatrixInfo()">📊 Matrix Info</button>
                        </div>
                    </form>
                </div>
                
                <div id="results" class="results-section" style="display: none;">
                    <h2>📋 Verification Results</h2>
                    <div id="statsGrid" class="stats-grid"></div>
                    <div id="componentResults"></div>
                    <div id="reportSection" class="report-section" style="display: none;"></div>
                </div>
                
                <div id="matrixInfo" style="display: none;">
                    <h2>📊 Matrix Information</h2>
                    <div id="matrixDetails"></div>
                </div>
            </div>
            
            <script>
                document.getElementById('searchForm').addEventListener('submit', async function(e) {
                    e.preventDefault();
                    
                    const query = document.getElementById('query').value.trim();
                    const confidence = parseFloat(document.getElementById('confidence').value);
                    
                    if (!query) {
                        alert('Please enter a search query');
                        return;
                    }
                    
                    // Show loading
                    const resultsDiv = document.getElementById('results');
                    resultsDiv.style.display = 'block';
                    resultsDiv.innerHTML = '<div class="loading">🔄 Processing through integrated pipeline...</div>';
                    
                    try {
                        const response = await fetch('/api/search', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({
                                query: query,
                                top_k: 10,
                                min_confidence: confidence,
                                use_asp_solver: true
                            })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            displayResults(data);
                        } else {
                            resultsDiv.innerHTML = `<div style="color: red;">❌ Error: ${data.error}</div>`;
                        }
                        
                    } catch (error) {
                        resultsDiv.innerHTML = `<div style="color: red;">❌ Network Error: ${error.message}</div>`;
                    }
                });
                
                function displayResults(data) {
                    const resultsDiv = document.getElementById('results');
                    const statsGrid = document.getElementById('statsGrid');
                    const componentResults = document.getElementById('componentResults');
                    const reportSection = document.getElementById('reportSection');
                    
                    // Display stats
                    const verificationSummary = data.verification_report.summary || {};
                    statsGrid.innerHTML = `
                        <div class="stat-card">
                            <div class="stat-value">${(data.confidence_score * 100).toFixed(1)}%</div>
                            <div class="stat-label">Overall Confidence</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${verificationSummary.valid_components || 0}</div>
                            <div class="stat-label">Verified Components</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${(verificationSummary.validation_rate * 100 || 0).toFixed(1)}%</div>
                            <div class="stat-label">Matrix Validation Rate</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${data.asp_solutions_count || 0}</div>
                            <div class="stat-label">ASP Solutions</div>
                        </div>
                    `;
                    
                    // Display component recommendations
                    let componentsHtml = '<h3>🎯 Verified Component Recommendations</h3>';
                    
                    const components = data.final_recommendation.components || [];
                    components.forEach((comp, index) => {
                        const verification = comp.verification || {};
                        const confidence = verification.confidence_score || 0;
                        const isVerified = verification.verified || false;
                        
                        componentsHtml += `
                            <div class="component-card">
                                <div class="component-header">
                                    <div class="component-title">
                                        ${index + 1}. ${comp.name || 'Unknown Component'}
                                        <span class="verification-badge ${isVerified ? '' : 'failed'}">
                                            ${isVerified ? '✅ Verified' : '❌ Failed'}
                                        </span>
                                    </div>
                                </div>
                                
                                <div class="component-meta">
                                    <strong>ID:</strong> ${comp.id || 'N/A'} | 
                                    <strong>Category:</strong> ${comp.category || 'N/A'} | 
                                    <strong>Manufacturer:</strong> ${comp.manufacturer || 'N/A'}
                                </div>
                                
                                <div>
                                    <strong>Matrix Confidence:</strong>
                                    <div class="confidence-bar">
                                        <div class="confidence-fill" style="width: ${confidence * 100}%"></div>
                                    </div>
                                    ${(confidence * 100).toFixed(1)}%
                                </div>
                                
                                <div>
                                    <strong>Combined Score:</strong> ${(comp.combined_score || 0).toFixed(3)}
                                </div>
                                
                                ${comp.use_cases ? `
                                <div class="process-tags">
                                    <strong>Use Cases:</strong><br>
                                    ${comp.use_cases.map(uc => `<span class="process-tag">${uc}</span>`).join('')}
                                </div>
                                ` : ''}
                            </div>
                        `;
                    });
                    
                    componentResults.innerHTML = componentsHtml;
                    
                    // Show comprehensive report button
                    componentResults.innerHTML += `
                        <button class="btn" onclick="showReport()" style="margin-top: 20px;">
                            📄 Show Comprehensive Report
                        </button>
                    `;
                    
                    // Store report data
                    window.currentReport = data.comprehensive_report;
                }
                
                function showReport() {
                    const reportSection = document.getElementById('reportSection');
                    reportSection.innerHTML = window.currentReport || 'No report available';
                    reportSection.style.display = 'block';
                    reportSection.scrollIntoView({ behavior: 'smooth' });
                }
                
                async function getMatrixInfo() {
                    try {
                        const response = await fetch('/api/matrix-info');
                        const data = await response.json();
                        
                        if (data.success) {
                            const matrixDiv = document.getElementById('matrixInfo');
                            matrixDiv.innerHTML = `
                                <div class="stats-grid">
                                    <div class="stat-card">
                                        <div class="stat-value">${data.processes_count}</div>
                                        <div class="stat-label">Production Processes</div>
                                    </div>
                                    <div class="stat-card">
                                        <div class="stat-value">${data.modular_elements_count}</div>
                                        <div class="stat-label">Modular Elements</div>
                                    </div>
                                </div>
                                
                                <h3>Available Processes:</h3>
                                <div style="columns: 2; column-gap: 20px;">
                                    ${Object.entries(data.process_mapping).map(([id, name]) => 
                                        `<div style="break-inside: avoid; margin-bottom: 5px;">
                                            <strong>${id}:</strong> ${name}
                                        </div>`
                                    ).join('')}
                                </div>
                            `;
                            matrixDiv.style.display = 'block';
                            matrixDiv.scrollIntoView({ behavior: 'smooth' });
                        }
                    } catch (error) {
                        alert('Error loading matrix info: ' + error.message);
                    }
                }
                
                async function searchCorrectArchitecture() {
                    const query = document.getElementById('query').value.trim();
                    
                    if (!query) {
                        alert('Please enter a search query');
                        return;
                    }
                    
                    // Show loading
                    document.getElementById('results').style.display = 'block';
                    document.getElementById('statsGrid').innerHTML = '<div class="loading">🔄 Processing through AI-MAC → ASP Pipeline...</div>';
                    document.getElementById('componentResults').innerHTML = '';
                    
                    try {
                        const response = await fetch('/api/search_correct', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                            },
                            body: JSON.stringify({
                                query: query,
                                top_k: 10
                            })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            // Display stats
                            document.getElementById('statsGrid').innerHTML = `
                                <div class="stat-card">
                                    <div class="stat-value">${data.ai_mac_recommendations_count}</div>
                                    <div class="stat-label">AI-MAC Recommendations</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-value">${data.asp_verified_count}</div>
                                    <div class="stat-label">ASP Verified</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-value">${(data.verification_rate * 100).toFixed(1)}%</div>
                                    <div class="stat-label">Verification Rate</div>
                                </div>
                                <div class="stat-card">
                                    <div class="stat-value">${data.average_confidence.toFixed(2)}</div>
                                    <div class="stat-label">Avg Confidence</div>
                                </div>
                            `;
                            
                            // Display components
                            const componentResults = document.getElementById('componentResults');
                            let componentsHtml = `<h3>✅ Verified Components (${data.final_components.length})</h3>`;
                            
                            data.final_components.forEach((comp, index) => {
                                componentsHtml += `
                                    <div class="component-card verified">
                                        <div class="component-header">
                                            <h4>${comp.name}</h4>
                                            <span class="confidence-badge">${(comp.final_confidence * 100).toFixed(1)}%</span>
                                        </div>
                                        
                                        <div class="component-meta">
                                            <strong>ID:</strong> ${comp.id} | 
                                            <strong>Status:</strong> ${comp.verification_status}
                                        </div>
                                        
                                        <div class="score-breakdown">
                                            <div><strong>AI-MAC Score:</strong> ${(comp.ai_mac_score * 100).toFixed(1)}%</div>
                                            <div><strong>ASP Confidence:</strong> ${(comp.asp_confidence * 100).toFixed(1)}%</div>
                                            <div><strong>Final Confidence:</strong> ${(comp.final_confidence * 100).toFixed(1)}%</div>
                                        </div>
                                        
                                        <div class="confidence-bar">
                                            <div class="confidence-fill" style="width: ${comp.final_confidence * 100}%"></div>
                                        </div>
                                    </div>
                                `;
                            });
                            
                            componentResults.innerHTML = componentsHtml;
                            
                            // Add architecture info
                            componentResults.innerHTML += `
                                <div class="architecture-info" style="margin-top: 20px; padding: 15px; background: #e8f5e8; border-radius: 8px;">
                                    <h4>🏗️ Pipeline Architecture: ${data.architecture}</h4>
                                    <p>This result was generated using the correct architecture where AI-MAC similarity search provides initial recommendations, which are then verified through ASP constraints based on the numeric matrix rules.</p>
                                </div>
                            `;
                            
                        } else {
                            document.getElementById('componentResults').innerHTML = `<div class="error">❌ ${data.error}</div>`;
                        }
                        
                    } catch (error) {
                        document.getElementById('componentResults').innerHTML = `<div class="error">❌ Network error: ${error.message}</div>`;
                    }
                }
                
                // Example queries for quick testing
                const exampleQueries = [
                    "KUKA robot for automated labeling with vision guidance",
                    "SIEMENS PLC system for production control",
                    "Complete testing solution for quality assurance",
                    "Vision system for offset detection and DMC reading",
                    "Palletizing equipment with robot integration"
                ];
                
                function loadExample(index) {
                    document.getElementById('query').value = exampleQueries[index] || '';
                }
                
                // Add example buttons
                window.addEventListener('load', function() {
                    const searchSection = document.querySelector('.search-section');
                    let examplesHtml = '<div style="margin-top: 15px;"><strong>Quick Examples:</strong><br>';
                    exampleQueries.forEach((query, index) => {
                        examplesHtml += `<button type="button" class="btn btn-secondary" style="margin: 5px; padding: 8px 12px; font-size: 0.9em;" onclick="loadExample(${index})">${query.substring(0, 30)}...</button>`;
                    });
                    examplesHtml += '</div>';
                    searchSection.innerHTML += examplesHtml;
                });
            </script>
        </body>
        </html>
        """
    
    def run(self, host='0.0.0.0', port=5001, debug=False):
        """Run the enhanced web interface"""
        print(f"\n🌐 Enhanced Web Interface starting...")
        print(f"📊 Matrix Verification: ✅ Active")
        print(f"🔍 Similarity Search: {'✅ Active' if self.unified_assistant.similarity_engine else '⚠️  Fallback Mode'}")
        print(f"🧠 ASP Solver: ✅ Active")
        print(f"🌍 Access at: http://localhost:{port}")
        print("=" * 60)
        
        self.app.run(host=host, port=port, debug=debug)


def main():
    """Main function to run the enhanced web application"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        # Create and run enhanced web interface
        web_interface = EnhancedWebInterface()
        web_interface.run(debug=False, port=5001)
        
    except Exception as e:
        logger.error(f"Failed to start enhanced web interface: {e}")
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
