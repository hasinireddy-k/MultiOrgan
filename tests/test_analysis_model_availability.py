import io
import unittest
from unittest.mock import patch

from app import app
from multi_organ_ai.analysis_service import analyze_scan


class AnalysisDemoModeTests(unittest.TestCase):
    def test_scan_analysis_dispatches_to_the_selected_organ(self):
        with patch(
            "multi_organ_ai.analysis_service.analyze_brain",
            return_value={"brain_prediction": "Tumor Detected"},
        ) as analyze_brain:
            result = analyze_scan("brain", "unused")

        self.assertEqual(result["brain_prediction"], "Tumor Detected")
        analyze_brain.assert_called_once_with("unused")

    def test_unknown_organ_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported disease type"):
            analyze_scan("kidney", "unused")

    def test_analyze_route_returns_result_and_cleans_uploaded_scan(self):
        demo_result = {
            "brain_graph_html": '<div id="demo-result"></div>',
            "brain_prediction": "Tumor Detected",
            "brain_disease_name": "Brain Tumor",
        }
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["doctor_authenticated"] = True

            with patch("app.save_scan_uploads", return_value="unused"):
                with patch("app.cleanup_scan_uploads") as cleanup:
                    with patch("app._register_patient"):
                        with patch("app._set_last_report"):
                            with patch(
                                "multi_organ_ai.analysis_service.analyze_scan",
                                return_value=demo_result,
                            ) as analyze_mock:
                                response = client.post(
                                    "/analyze",
                                    data={
                                        "disease_type": "brain",
                                        "disease_files": (io.BytesIO(b"image"), "scan.png"),
                                    },
                                    content_type="multipart/form-data",
                                )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Experimental estimates from image-processing heuristics", response.data)
        analyze_mock.assert_called_once_with("brain", "unused")
        cleanup.assert_called_once_with("unused")


if __name__ == "__main__":
    unittest.main()
