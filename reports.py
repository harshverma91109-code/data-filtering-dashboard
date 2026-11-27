from io import BytesIO
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet

from pptx import Presentation
from pptx.util import Inches, Pt


def create_excel(df):
    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="xlsxwriter"
    ) as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Filtered Data"
        )

        workbook = writer.book
        worksheet = writer.sheets["Filtered Data"]

        header_format = workbook.add_format({
            "bold": True,
            "bg_color": "#1F4E78",
            "font_color": "white",
            "border": 1
        })

        for col_num, column in enumerate(df.columns):
            worksheet.write(
                0,
                col_num,
                column,
                header_format
            )

            worksheet.set_column(
                col_num,
                col_num,
                18
            )

    output.seek(0)
    return output.getvalue()


def create_pdf(df):
    output = BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()

    elements = [
        Paragraph(
            "Data Analytics Dashboard Report",
            styles["Title"]
        ),
        Spacer(1, 12),
        Paragraph(
            f"Total Records: {len(df)}",
            styles["Normal"]
        ),
        Spacer(1, 12)
    ]

    # PDF preview: first 30 rows and 8 columns.
    preview = df.iloc[:30, :8].copy()
    preview = preview.fillna("").astype(str)

    table_data = [
        list(preview.columns)
    ] + preview.values.tolist()

    table = Table(
        table_data,
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.whitesmoke
        ])
    ]))

    elements.append(table)
    doc.build(elements)

    output.seek(0)
    return output.getvalue()


def create_powerpoint(df):
    prs = Presentation()

    # Title slide.
    slide = prs.slides.add_slide(
        prs.slide_layouts[0]
    )

    slide.shapes.title.text = "Data Analytics Report"
    slide.placeholders[1].text = (
        f"Total Records: {len(df)}\n"
        f"Total Columns: {len(df.columns)}"
    )

    # Data preview slide.
    slide = prs.slides.add_slide(
        prs.slide_layouts[5]
    )

    slide.shapes.title.text = "Filtered Data Preview"

    preview = df.iloc[:10, :6].copy()
    preview = preview.fillna("").astype(str)

    rows = len(preview) + 1
    cols = max(len(preview.columns), 1)

    table = slide.shapes.add_table(
        rows,
        cols,
        Inches(0.3),
        Inches(1.3),
        Inches(9.0),
        Inches(4.8)
    ).table

    for col_index, column in enumerate(preview.columns):
        cell = table.cell(0, col_index)
        cell.text = str(column)

    for row_index, row in enumerate(
        preview.itertuples(index=False, name=None),
        start=1
    ):
        for col_index, value in enumerate(row):
            table.cell(row_index, col_index).text = str(value)

    # Reduce table font size.
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(8)

    output = BytesIO()
    prs.save(output)

    output.seek(0)
    return output.getvalue()
