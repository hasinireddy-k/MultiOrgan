import unittest
from unittest.mock import patch

from flask import session

from app import app, render_home


class DashboardRecommendationTests(unittest.TestCase):
    def _render_dashboard(self, **context):
        with app.test_request_context("/"):
            session["doctor_authenticated"] = True
            return render_home(**context)

    def test_brain_result_shows_matching_video_and_literature_links(self):
        html = self._render_dashboard(
            brain_disease_name="Brain Tumor",
            brain_graph_html='<div id="brain-output"></div>',
        )

        self.assertIn("Related Resources: Brain Tumor", html)
        self.assertIn("brain%20tumor%20MRI%20radiology%20educational%20videos", html)
        self.assertIn("Search PubMed", html)
        self.assertIn(
            "pubmed.ncbi.nlm.nih.gov/?term=brain%20tumor%20MRI%20radiology",
            html,
        )
        self.assertLess(html.index("Brain surface estimate"), html.index("Export to Email"))
        self.assertLess(html.index("Export to Email"), html.index('id="learning"'))
        self.assertIn("var shouldJumpToResults = true;", html)

    def test_progression_result_gets_matching_resources(self):
        html = self._render_dashboard(
            lung_relative_growth=12.5,
            lung_progression_graph_html='<div id="lung-progression"></div>',
        )

        self.assertIn("Related Resources: Lung progression", html)
        self.assertIn("lung%20CT%20nodule%20progression%20educational%20videos", html)

    def test_learning_resources_are_hidden_before_a_result(self):
        html = self._render_dashboard()

        self.assertNotIn('id="learning"', html)

    def test_dashboard_links_recent_cases_to_profile(self):
        html = self._render_dashboard(
            patient_history=[{
                "patient_name": "Recent Patient",
                "disease_type": "brain",
                "stage": "analysis",
                "timestamp": "29 Dec 2026",
            }],
        )

        self.assertIn('href="/profile#recent-cases"', html)
        self.assertIn("View them in your Case Intelligence Profile.", html)
        self.assertNotIn("Recent Patient", html)

    def test_doctor_profile_displays_recent_cases(self):
        profile_data = {
            "total_cases": 1,
            "total_patients": 1,
            "recovering_patients": [],
            "recovered_patients": [],
            "disease_counts": {"brain": 1},
            "case_studies": [{
                "patient_name": "Recent Patient",
                "disease_type": "brain",
                "stage": "analysis",
                "clinical_status": "recovering",
                "timestamp": "29 Dec 2026",
            }],
        }
        with app.test_client() as client:
            with client.session_transaction() as doctor_session:
                doctor_session["doctor_authenticated"] = True
                doctor_session["doctor_profile"] = {
                    "name": "Dr. Example",
                    "username": "example",
                }
            with patch("app._profile_snapshot", return_value=profile_data):
                html = client.get("/profile").get_data(as_text=True)

        self.assertIn("Recent Cases", html)
        self.assertIn("Recent Patient", html)

    def test_analysis_form_accepts_images_without_modality_selector(self):
        html = self._render_dashboard()

        self.assertNotIn('name="scan_modality"', html)
        self.assertNotIn("Diagnosis is unavailable", html)
        self.assertIn('<button class="btn" type="submit">Analyze Scan</button>', html)

    def test_analysis_result_mentions_experimental_estimates(self):
        html = self._render_dashboard(
            brain_graph_html='<div id="brain-output"></div>',
        )

        self.assertIn("Experimental estimates from image-processing heuristics", html)

    def test_analysis_metadata_is_rendered_with_result(self):
        html = self._render_dashboard(
            analysis_patient_name="Sample Patient",
            selected_disease="brain",
            scan_slice_count=24,
            scan_input_mb=8.5,
            brain_graph_html='<div id="brain-output"></div>',
        )

        self.assertIn("Sample Patient", html)
        self.assertIn("24 slices", html)
        self.assertIn("8.5 MB", html)


if __name__ == "__main__":
    unittest.main()
