"""The shared one-page report builds a valid single-page PDF."""
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from shared.report import chart_style, pdf_report  # noqa: E402


def test_report_is_a_one_page_pdf():
    chart_style()
    fig, ax = plt.subplots(figsize=(4, 2.5))
    ax.plot([1, 2, 3], [1, 4, 9])
    pdf = pdf_report("Test report", "As of today", [("A", "1"), ("B", "2")], ["One sentence."], [(fig, "A caption.")],
                     [("Table", [["x", "y"], ["1", "2"]])], "Test source")
    assert pdf.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page[^s]", pdf)) == 1  # exactly one page
