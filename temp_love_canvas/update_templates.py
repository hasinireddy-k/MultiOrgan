from pathlib import Path

base = Path('templates')

dashboard = '''{% extends "base.html" %}

{% block title %}{{ app_name }} | Dashboard{% endblock %}
{% block body_class %}dashboard-shell{% endblock %}

{% block content %}
<div class="particles">
    <div class="particle brain"></div>
    <div class="particle heart"></div>
    <div class="particle lungs"></div>
    <div class="particle liver"></div>
</div>
<a class="profile-icon" href="/profile" title="Profile">P</a>
<div class="wrap">
    <div class="nav">
        <div class="brand"><span class="g">{{ app_name }}</span> Clinical Companion</div>
        <div class="nav-right">
            <div class="pill">{{ doctor_profile.name or 'Doctor' }}</div>
            <div class="pill">{{ doctor_profile.hospital }}</div>
        </div>
    </div>

    <div class="hero">
        <div>
            <h1>Transform Routine Scans Into Clinical Insight</h1>
            <p>Professional imaging workspace with AI diagnosis, progression tracking, full-size 3D clinical output, and physician-ready report export.</p>
            <div class="quick">
                <a class="q orange" href="#intake">Run Diagnosis</a>
                <a class="q green" href="#progression">Run Progression</a>
                <a class="q blue" href="#learning">Explore Learning</a>
            </div>
        </div>
        <div class="art"></div>
    </div>

    {% set has_output = heart_graph_html or brain_graph_html or lung_graph_html or liver_graph_html or heart_progression_graph_html or brain_progression_graph_html or lung_progression_graph_html or liver_progression_graph_html %}
    {% if has_output %}
    <div class="viewer">
        <aside class="viewer-tools">
            <h3>Output Actions</h3>
            <form class="tool-form" action="/report/download" method="get">
                <button class="btn" type="submit">Download Report</button>
            </form>
            <form class="tool-form" action="/report/export_email" method="post">
                <label>Recipient Email</label>
                <input type="email" name="recipient_email" value="{{ doctor_profile.email or '' }}" required>
                <button class="btn" type="submit">Export to Email</button>
            </form>
            {% if export_error is defined %}<div class="status error">{{ export_error }}</div>{% endif %}
            {% if export_success is defined %}<div class="status ok">{{ export_success }}</div>{% endif %}
        </aside>
        <div class="viz-toolbar">
            <button class="btn" type="button" id="fullscreenBtn">Full Screen Output</button>
        </div>
        <div class="viz-stage" id="vizStage">
            {% if heart_graph_html %}
            <div class="graph-block">
                <h3>Heart 2D-to-3D Reconstruction</h3>
                {{ heart_graph_html|safe }}
            </div>
            {% endif %}
            {% if brain_graph_html %}
            <div class="graph-block">
                <h3>Brain 2D-to-3D Reconstruction</h3>
                {{ brain_graph_html|safe }}
            </div>
            {% endif %}
            {% if lung_graph_html %}
            <div class="graph-block">
                <h3>Lung 2D-to-3D Reconstruction</h3>
                {{ lung_graph_html|safe }}
            </div>
            {% endif %}
            {% if liver_graph_html %}
            <div class="graph-block">
                <h3>Liver 2D-to-3D Reconstruction</h3>
                {{ liver_graph_html|safe }}
            </div>
            {% endif %}
            {% if heart_progression_graph_html %}
            <div class="graph-block">
                <h3>Heart Disease Progression 3D View</h3>
                {{ heart_progression_graph_html|safe }}
            </div>
            {% endif %}
            {% if brain_progression_graph_html %}
            <div class="graph-block">
                <h3>Brain Disease Progression 3D View</h3>
                {{ brain_progression_graph_html|safe }}
            </div>
            {% endif %}
            {% if lung_progression_graph_html %}
            <div class="graph-block">
                <h3>Lung Disease Progression 3D View</h3>
                {{ lung_progression_graph_html|safe }}
            </div>
            {% endif %}
            {% if liver_progression_graph_html %}
            <div class="graph-block">
                <h3>Liver Disease Progression 3D View</h3>
                {{ liver_progression_graph_html|safe }}
            </div>
            {% endif %}
            {% if not heart_graph_html and not brain_graph_html and not lung_graph_html and not liver_graph_html and not heart_progression_graph_html and not brain_progression_graph_html and not lung_progression_graph_html and not liver_progression_graph_html %}
            <div class="empty-viewer">
                Run a diagnosis or progression study to display the reconstruction or progression visualization here.
            </div>
            {% endif %}
        </div>
    </div>

    <div class="grid">
        {% if heart_tumor_percentage is defined %}
        <div class="panel">
            <h2>Heart Output Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ heart_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ heart_severity }}</div>
                <div><b>Growth %:</b> {{ heart_growth_percentage }} %</div>
            </div>
        </div>
        {% endif %}
        {% if brain_prediction is defined %}
        <div class="panel">
            <h2>Brain Output Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ brain_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ brain_severity }}</div>
                <div><b>Growth %:</b> {{ brain_growth_percentage }} %</div>
            </div>
        </div>
        {% endif %}
        {% if lung_prediction is defined %}
        <div class="panel">
            <h2>Lung Output Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ lung_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ lung_severity }}</div>
                <div><b>Risk Score:</b> {{ lung_risk_score }} / 100</div>
                <div><b>Growth %:</b> {{ lung_growth_percentage }} %</div>
            </div>
        </div>
        {% endif %}
        {% if liver_prediction is defined %}
        <div class="panel">
            <h2>Liver Output Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ liver_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ liver_severity }}</div>
                <div><b>Risk Score:</b> {{ liver_risk_score }} / 100</div>
                <div><b>Growth %:</b> {{ liver_growth_percentage }} %</div>
            </div>
        </div>
        {% endif %}
        {% if heart_relative_growth is defined %}
        <div class="panel">
            <h2>Heart Progression Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ heart_progression_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ heart_progression_severity }}</div>
                <div><b>Growth:</b> {{ heart_absolute_growth }}</div>
                <div><b>Growth %:</b> {{ heart_relative_growth }} %</div>
            </div>
        </div>
        {% endif %}
        {% if brain_relative_growth is defined %}
        <div class="panel">
            <h2>Brain Progression Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ brain_progression_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ brain_progression_severity }}</div>
                <div><b>Growth:</b> {{ brain_absolute_growth }}</div>
                <div><b>Growth %:</b> {{ brain_relative_growth }} %</div>
            </div>
        </div>
        {% endif %}
        {% if lung_relative_growth is defined %}
        <div class="panel">
            <h2>Lung Progression Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ lung_progression_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ lung_progression_severity }}</div>
                <div><b>Growth:</b> {{ lung_absolute_growth }}</div>
                <div><b>Growth %:</b> {{ lung_relative_growth }} %</div>
            </div>
        </div>
        {% endif %}
        {% if liver_relative_growth is defined %}
        <div class="panel">
            <h2>Liver Progression Summary</h2>
            <div class="history-item">
                <div><b>Disease Type:</b> {{ liver_progression_disease_type }}</div>
                <div><b>Severity / Risk:</b> {{ liver_progression_severity }}</div>
                <div><b>Growth:</b> {{ liver_absolute_growth }}</div>
                <div><b>Growth %:</b> {{ liver_relative_growth }} %</div>
            </div>
        </div>
        {% endif %}
    </div>
    {% endif %}

    <div class="grid">
        <div class="panel" id="intake">
            <h2>Unified Disease Intake</h2>
            <form class="form" action="/analyze" method="post" enctype="multipart/form-data">
                <div class="split">
                    <div><label>Patient Name</label><input type="text" name="patient_name" required></div>
                    <div>
                        <label>Disease Type</label>
                        <select name="disease_type" required>
                            <option value="heart" {% if selected_disease == 'heart' %}selected{% endif %}>Heart</option>
                            <option value="brain" {% if selected_disease == 'brain' %}selected{% endif %}>Brain</option>
                            <option value="lung" {% if selected_disease == 'lung' %}selected{% endif %}>Lung</option>
                            <option value="liver" {% if selected_disease == 'liver' %}selected{% endif %}>Liver</option>
                        </select>
                    </div>
                </div>
                <div class="split">
                    <div>
                        <label>Patient Status</label>
                        <select name="clinical_status" required>
                            <option value="recovering">Recovering</option>
                            <option value="recovered">Recovered</option>
                        </select>
                    </div>
                    <div><label>Files</label><input type="file" name="disease_files" multiple required></div>
                </div>
                <button class="btn" type="submit">Run AI Diagnosis</button>
                {% if result_error is defined %}<div class="status error">{{ result_error }}</div>{% endif %}
            </form>
        </div>

        <div class="panel">
            <h2>Insight Cards</h2>
            <div class="cards">
                <div class="card"><h3>Heart Risk Score</h3><div class="kpi {% if heart_tumor_percentage is defined and heart_tumor_percentage > 60 %}high{% elif heart_tumor_percentage is defined and heart_tumor_percentage > 35 %}mid{% else %}low{% endif %}">{% if heart_tumor_percentage is defined %}{{ heart_tumor_percentage }} / 100{% else %}No Data{% endif %}</div></div>
                <div class="card"><h3>Brain Risk Score</h3><div class="kpi {% if brain_risk_score is defined and brain_risk_score > 60 %}high{% elif brain_risk_score is defined and brain_risk_score > 35 %}mid{% else %}low{% endif %}">{% if brain_risk_score is defined %}{{ brain_risk_score }} / 100{% else %}No Data{% endif %}</div></div>
                <div class="card"><h3>Lung Risk Score</h3><div class="kpi {% if lung_risk_score is defined and lung_risk_score > 60 %}high{% elif lung_risk_score is defined and lung_risk_score > 35 %}mid{% else %}low{% endif %}">{% if lung_risk_score is defined %}{{ lung_risk_score }} / 100{% else %}No Data{% endif %}</div></div>
                <div class="card"><h3>Liver Risk Score</h3><div class="kpi {% if liver_risk_score is defined and liver_risk_score > 60 %}high{% elif liver_risk_score is defined and liver_risk_score > 35 %}mid{% else %}low{% endif %}">{% if liver_risk_score is defined %}{{ liver_risk_score }} / 100{% else %}No Data{% endif %}</div></div>
            </div>
        </div>
    </div>

    <div class="panel" id="progression">
        <h2>Progression Studio</h2>
        <form class="form" action="/progression/run" method="post" enctype="multipart/form-data">
            <div class="split">
                <div><label>Patient Name</label><input type="text" name="progression_patient_name" required></div>
                <div>
                    <label>Progression Type</label>
                    <select name="progression_disease_type" required>
                        <option value="heart" {% if progression_selected_disease == 'heart' %}selected{% endif %}>Heart</option>
                        <option value="brain" {% if progression_selected_disease == 'brain' %}selected{% endif %}>Brain</option>
                        <option value="lung" {% if progression_selected_disease == 'lung' %}selected{% endif %}>Lung</option>
                        <option value="liver" {% if progression_selected_disease == 'liver' %}selected{% endif %}>Liver</option>
                    </select>
                </div>
            </div>
            <div class="split">
                <div><label>Patient Status</label><select name="progression_status" required><option value="recovering">Recovering</option><option value="recovered">Recovered</option></select></div>
                <div><label>Interval Value (Optional, Brain)</label><input type="number" name="interval_value" min="1" value="1"></div>
            </div>
            <div class="split">
                <div><label>T1 Files</label><input type="file" name="t1_files" multiple required></div>
                <div><label>T2 Files</label><input type="file" name="t2_files" multiple required></div>
            </div>
            <div><label>Interval Unit (Optional, Brain)</label><select name="interval_unit"><option value="week">Week(s)</option><option value="month">Month(s)</option></select></div>
            <button class="btn" type="submit">Run Progression</button>
            {% if progression_error is defined %}<div class="status error">{{ progression_error }}</div>{% endif %}
        </form>
    </div>

    <div class="learning" id="learning">
        <h2>Related Videos & Books</h2>
        <div class="resources">
            <div class="resource-box">
                <h3>Curated Videos</h3>
                <div class="resource-list">
                    <div class="resource">
                        <b>3D Radiology Reconstruction Masterclass</b><br>
                        <a href="https://www.youtube.com/results?search_query=radiology+3d+reconstruction+tutorial">Watch videos</a>
                        <small>Why watch: sharpens scan-to-model interpretation and contour understanding.</small>
                    </div>
                    <div class="resource">
                        <b>Brain MRI Tumor Pattern Bootcamp</b><br>
                        <a href="https://www.youtube.com/results?search_query=brain+tumor+mri+radiology+teaching+cases">Watch videos</a>
                        <small>Why watch: teaches high-yield lesion pattern recognition from real cases.</small>
                    </div>
                    <div class="resource">
                        <b>Chest CT Rapid Reporting Series</b><br>
                        <a href="https://www.youtube.com/results?search_query=lung+ct+reporting+radiology+cases">Watch videos</a>
                        <small>Why watch: improves lung and mediastinal finding confidence.</small>
                    </div>
                </div>
            </div>
            <div class="resource-box">
                <h3>Books & Reading</h3>
                <div class="resource-list">
                    <div class="resource">
                        <b>Grainger & Allison's Diagnostic Radiology</b><br>
                        <small>Gold-standard multi-volume reference for advanced imaging practice.</small>
                    </div>
                    <div class="resource">
                        <b>Fundamentals of Body CT</b><br>
                        <small>Practical framework for chest/abdomen/pelvis CT interpretation.</small>
                    </div>
                    <div class="resource">
                        <b>Learning Radiology</b><br>
                        <small>Fast pattern-based approach for day-to-day diagnostic accuracy.</small>
                    </div>
                    <div class="resource">
                        <b>Latest PubMed Imaging Papers</b><br>
                        <a href="https://pubmed.ncbi.nlm.nih.gov/?term=medical+imaging+diagnosis">Read latest studies</a>
                        <small>Stay current with evidence-backed model and imaging updates.</small>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}

{% block scripts %}
<script>
    (function () {
        var fullscreenBtn = document.getElementById("fullscreenBtn");
        var vizStage = document.getElementById("vizStage");
        if (fullscreenBtn && vizStage) {
            fullscreenBtn.addEventListener("click", function () {
                if (!document.fullscreenElement) {
                    vizStage.requestFullscreen();
                } else {
                    document.exitFullscreen();
                }
            });
        }
    })();
</script>
{% endblock %}
'''

profile = '''{% extends "base.html" %}

{% block title %}{{ app_name }} | Profile{% endblock %}
{% block body_class %}profile-shell{% endblock %}

{% block content %}
<div class="particles">
    <div class="particle brain"></div>
    <div class="particle heart"></div>
    <div class="particle lungs"></div>
    <div class="particle liver"></div>
</div>
<a class="home" href="/" title="Back to Home">H</a>
<div class="wrap">
    <div class="box top">
        <div class="hero">
            <h1>Case Intelligence Profile</h1>
            <p>Doctor-centric case intelligence showing your previous studies, patient-type distribution, and recovery outcomes.</p>
        </div>
        <div class="doc">
            <h3>Doctor Profile</h3>
            <div class="name">{{ doctor_profile.name }}</div>
            <p><b>User:</b> {{ doctor_profile.username }}</p>
            <p><b>Staff ID:</b> {{ doctor_profile.staff_id }}</p>
            <p><b>Hospital:</b> {{ doctor_profile.hospital }}</p>
            <form action="/doctor/logout" method="post" style="margin-top:8px;">
                <button class="btn" type="submit">Logout</button>
            </form>
        </div>
    </div>

    <div class="box cards">
        <div class="card"><h4>Total Cases</h4><div class="value">{{ profile_data.total_cases }}</div></div>
        <div class="card"><h4>Total Patients</h4><div class="value">{{ profile_data.total_patients }}</div></div>
        <div class="card"><h4>Recovering</h4><div class="value">{{ profile_data.recovering_patients|length }}</div></div>
        <div class="card"><h4>Recovered</h4><div class="value">{{ profile_data.recovered_patients|length }}</div></div>
    </div>

    <div class="grid">
        <div class="box panel">
            <h2>Patient Type Count</h2>
            <div class="tags">
                {% if profile_data.disease_counts %}
                    {% for disease, count in profile_data.disease_counts.items() %}
                        <span class="tag">{{ disease|capitalize }}: {{ count }}</span>
                    {% endfor %}
                {% else %}
                    <span class="tag">No cases yet</span>
                {% endif %}
            </div>
        </div>

        <div class="box panel">
            <h2>Recovering Patients</h2>
            <div class="list">
                {% if profile_data.recovering_patients %}
                    {% for p in profile_data.recovering_patients %}
                        <div class="item">{{ p }}</div>
                    {% endfor %}
                {% else %}
                    <div class="item">No recovering patients recorded.</div>
                {% endif %}
            </div>
        </div>
    </div>

    <div class="grid">
        <div class="box panel">
            <h2>Recovered Patients</h2>
            <div class="list">
                {% if profile_data.recovered_patients %}
                    {% for p in profile_data.recovered_patients %}
                        <div class="item">{{ p }}</div>
                    {% endfor %}
                {% else %}
                    <div class="item">No recovered patients recorded.</div>
                {% endif %}
            </div>
        </div>

        <div class="box panel">
            <h2>Previous Case Studies</h2>
            <div class="list">
                {% if profile_data.case_studies %}
                    {% for c in profile_data.case_studies %}
                        <div class="item">
                            <div><b>{{ c.patient_name }}</b> | {{ c.disease_type|capitalize }} | {{ c.stage|capitalize }}</div>
                            <div class="muted">Status: {{ c.clinical_status|capitalize }} | {{ c.timestamp }}</div>
                        </div>
                    {% endfor %}
                {% else %}
                    <div class="item">No case studies yet.</div>
                {% endif %}
            </div>
        </div>
    </div>
</div>
{% endblock %}
'''

result = '''{% extends "base.html" %}

{% block title %}{{ app_name }} | 3D Result{% endblock %}
{% block body_class %}result-shell{% endblock %}

{% block content %}
<div class="result-card">
    <h1>3D Organ Reconstruction</h1>
    {{ graph_html|safe }}
    <a href="/">Back</a>
</div>
{% endblock %}
'''

(base / 'dashboard.html').write_text(dashboard, encoding='utf-8')
(base / 'profile.html').write_text(profile, encoding='utf-8')
(base / 'result.html').write_text(result, encoding='utf-8')
print('wrote templates')
