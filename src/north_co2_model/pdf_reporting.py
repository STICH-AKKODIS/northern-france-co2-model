import io

from dataclasses import dataclass

from fpdf import FPDF, FontFace
from fpdf.outline import TableOfContents
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go



PDF_COLORS = {
    "ink": "#102235",
    "muted": "#64748B",
    "capture": "#176B87",
    "purification": "#17A398",
    "transport": "#E59A31",
    "inactive": "#CBD5E1",
}

def fmt_money(value: float) -> str:
    if value >= 1e9:
        return f"€{value / 1e9:.2f} bn"
    if value >= 1e6:
        return f"€{value / 1e6:.1f} m"
    return f"€{value:,.0f}"


@dataclass
class PDF_REPORT_INPUT:
    # TODO Rework class definition ?
    _title_index = 0
    _subtitle_index = 0




class PDF(FPDF):
    def header(self):
        # Rendering logo:
        self.image("docs/STICH_Logo.png", 10, 8, 33)
        self.image("docs/AKKODIS_Logo.png", 170, 8, 33)

        # Printing title:
        self.set_font("NotoSerif", style="B", size=15)
        width = max(self.get_string_width(part) for part in self.title.split("\n"))+ 6 # détermine la largeur max en séparant chacune des lignes (titre avec saut de ligne)
        self.set_x((210 - width) / 2)
        self.multi_cell(
            width,
            9,
            self.title,
            border=1,
            new_x="LMARGIN",
            new_y="NEXT",
            align="C",
        )
        # Performing a line break:
        self.ln(20)

    def footer(self):
        # Position cursor at 1.5 cm from bottom:
        self.set_y(-15)
        # Setting font: Times italic 8
        self.set_font("Times", style="I", size=8)
        # Printing creation date:
        self.cell(0, 10, f"Created on {self.creation_date.strftime('%d/%m/%Y %H:%M:%S')}", align="L")
        # Printing page number:
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="R")


def writeSectionTitle(pdf_doc: FPDF, pdf_data: PDF_REPORT_INPUT, titlename: str) -> None:
    """Function to write title in the report (level=0). Include set font, add to summary (Table Of Content) and increment title count and reset subtitle count.   !!! Warning : you must reset your font after calling it."""
    pdf_data._title_index += 1
    pdf_data._subtitle_index = 0
    
    pdf_doc.start_section(f"{pdf_data._title_index}. {titlename}", level=0)
    pdf_doc.set_font("NotoSerif", size=18)
    pdf_doc.multi_cell(0, 5, f"{pdf_data._title_index}. {titlename}", 
                   new_x="LMARGIN", new_y="NEXT")
    pdf_doc.ln(2)


def writeSubSectionTitle(pdf_doc: FPDF, pdf_data: PDF_REPORT_INPUT, subtitlename: str) -> None:
    """Function to write title in the report (level=1). Include set font, add to summary (Table Of Content) and increment subtitle count.   !!! Warning : you must reset your font after calling it."""
    pdf_data._subtitle_index += 1

    pdf_doc.start_section(f"{pdf_data._title_index}.{pdf_data._subtitle_index}.\t{subtitlename}", level=1)
    pdf_doc.set_font("NotoSerif", "B", size=11)
    pdf_doc.multi_cell(0, 5, f"{pdf_data._title_index}.{pdf_data._subtitle_index}. {subtitlename}", 
                   new_x="LMARGIN", new_y="NEXT")
    pdf_doc.ln(2)


def generate_pdf_section_overview(pdf_doc, pdf_data) -> None:
    """ Function to generate the overview and key points of the STICH reporting """
    print(f"[PDF] Overview generation section")

    # start page content
    writeSectionTitle(pdf_doc, pdf_data, "Introduction")

    pdf_doc.set_font("NotoSerif", size=11)
    pdf_doc.multi_cell(0, 5, f"{pdf_data.scenario['description']}", new_x="LMARGIN", new_y="NEXT")
    pdf_doc.ln(8)
    
    # Add key project infos
    writeSubSectionTitle(pdf_doc, pdf_data, "Key points")
    pdf_doc.set_font("NotoSerif", "B", size=11)
    pdf_doc.set_draw_color(0, 0, 0)
    pdf_doc.set_line_width(0.3)
    headings_style = FontFace(emphasis="BOLD", color=255, fill_color=(180, 180, 180))
    with pdf_doc.table(
        col_widths=(30, 30, 30),
        text_align=("LEFT", "LEFT", "LEFT"),
        headings_style=headings_style,
        line_height=5,
        width=130,
    ) as table:
        # Add decision table header
        headerRow = table.row()
        headerRow.min_height = 8
        headerRow.cell("Capture")
        headerRow.cell("Purification")
        headerRow.cell("Transport to sink")

        #Add decision table content
        pdf_doc.set_font("NotoSerif", "B", size=12)
        row1 = table.row()
        row1.min_height = 8
        row1.cell(f"{(pdf_data.summary['total_captured_before_purification_tpy'] / 1e6):.2f} Mt/y")
        row1.cell(f"{(pdf_data.summary['total_purified_co2_tpy'] / 1e6):.2f} Mt/y")
        row1.cell(f"{(pdf_data.summary['sink_received_after_pipeline_leakage_tpy'] / 1e6):.2f} Mt/y")

        pdf_doc.set_font("NotoSerif", "", size=10)
        row2 = table.row()
        row2.cell(f"{fmt_money(pdf_data.summary['capture_capex_eur'])} CAPEX\n"
                  f"€{pdf_data.summary['capture_cost_eur_per_t_received']:.1f}/t received")
        weighted_recovery = (
            pdf_data.summary["total_purified_co2_tpy"] / pdf_data.summary["total_captured_before_purification_tpy"]
            if pdf_data.summary["total_captured_before_purification_tpy"]
            else 0.0
        )
        row2.cell(f"{weighted_recovery:.1%} recovery\n"
                  f"{pdf_data.summary['product_spec_components_screened']}/{pdf_data.summary['product_spec_components_in_reference']} component screen\n"
                  "110 bar delivery"
            )
        row2.cell(
            f"{pdf_data.summary['pipeline_route_length_km']:.1f} km physical \n"
            f"({pdf_data.summary['pipeline_costed_route_length_km']:.1f} km costed)\n"
            f"{pdf_data.summary['minimum_network_pressure_bar']:.1f} bar minimum\n"
            f"{pdf_data.summary['pipeline_material_label']}"
            )
    pdf_doc.ln(8)

    # ==========================================================
    # KPIs Suite
    # ==========================================================
    lifecycle_cost_eur_per_t_avoided = (
        pdf_data.summary["total_chain_annual_cost_eur"]
        / pdf_data.summary["environmental_lifecycle_net_avoided_co2_tpy"]
        if pdf_data.summary["environmental_lifecycle_net_avoided_co2_tpy"] > 0
        else 0.0
    )
    
    pressure_margin = (
        pdf_data.summary["minimum_network_pressure_bar"]
        - pdf_data.inputs.config["transport"]["minimum_arrival_pressure_bar"]
    )
    kpis_main = [
        (
            "Lifecycle CO₂ avoided",
            f"{(pdf_data.summary['environmental_lifecycle_net_avoided_co2_tpy'] / 1e6):.2f} Mt/y",
            "Pipeline product minus all modeled annual climate burdens."
        ),
        (
            "Total CAPEX",
            fmt_money(pdf_data.summary["total_chain_capex_eur"]),
            ""
        ),
        (
            "Cost / t received",
            f"€{pdf_data.summary['full_chain_cost_eur_per_t_received']:.1f}/t",
            "Annualized capture, purification and transport cost per tonne received."
        ),
        (
            "Value headroom",
            f"€{pdf_data.carbon_value - lifecycle_cost_eur_per_t_avoided:.1f}/t\n (threshold €{pdf_data.carbon_value:.0f}/t)",
            "Selected CO₂ value less modeled full-chain cost per lifecycle tonne avoided."
        ),
        (
            "Receiver utilization",
            f"{pdf_data.summary['sink_utilization_fraction']:.0%}",
            "Pipeline product divided by the selected Dunkerque receiving capacity."
        ),
        (
            "Pressure margin",
            f"{pressure_margin:+.1f} bar",
            "Minimum modeled arrival pressure above the configured 85 bar constraint."
        ),
    ]

    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )

    with pdf_doc.table(
        align="LEFT",
        col_widths=(50, 40, 80),
        text_align=("LEFT", "CENTER", "LEFT"),
        width=190,
        line_height=5,
        headings_style=headings_style,
    ) as table:

        header = table.row()
        header.cell("Indicator")
        header.cell("Value")
        header.cell("Details")

        for label, value, details in kpis_main:
            pdf_doc.set_font("NotoSerif", "", 11)
            row = table.row()
            row.cell(label)
            pdf_doc.set_font("NotoSerif", "B", 11)
            row.cell(value)
            pdf_doc.set_font("NotoSerif", "", 9)
            row.cell(details)

    pdf_doc.ln(5)


    # Add decision table:
    pdf_doc.add_page()
    writeSubSectionTitle(pdf_doc, pdf_data, "Decision table")
    pdf_doc.set_font("NotoSerif", "", 11)

    pdf_doc.set_y(pdf_doc.get_y() + 2)  # add some vertical spacing between the table and the caption
    pdf_doc.multi_cell(0, 5, 
                   text=f"Independent gates are shown instead of a single composite score so that a strong result cannot hide a critical weakness.", 
                   new_x="LMARGIN", new_y="NEXT")
    pdf_doc.ln(2)

    pdf_doc.set_draw_color(0, 0, 0)
    pdf_doc.set_line_width(0.3)
    headings_style = FontFace(emphasis="BOLD", color=255, fill_color=(180, 180, 180))
    with pdf_doc.table(
        col_widths=(30, 12, 30, 50),
        text_align=("LEFT", "LEFT", "LEFT", "LEFT"),
        headings_style=headings_style,
        line_height=4.5,
        width=190,
    ) as table:
        # Add decision table header
        headerRow = table.row()
        headerRow.min_height = 8
        headerRow.cell("Decision gate")
        headerRow.cell("Status")
        headerRow.cell("Result")
        headerRow.cell("Management meaning")

        #Add decision table content
        pdf_doc.set_font("NotoSerif", size=10)
        for data_row in pdf_data.decision_rows:
            row = table.row()
            row.cell(data_row["Decision gate"])
            row.cell(data_row["Status"])
            row.cell(data_row["Result"])
            row.cell(data_row["Management meaning"])

    
def generate_pdf_section_capture(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the capture part of the STICH reporting """
    print(f"[PDF] Capture generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Capture section")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    pdf_doc.write_html(
        """
        <p align="justify">
        <b>What happen here:</b>
        eligible flue-gas streams are selected, CO₂ is separated using a
        source-specific technology, and annual plant availability is applied.
        Capture excludes later dehydration, polishing and compression.
        </p>
        """
    )    
    pdf_doc.ln(8)

    # Note : possible refactoring with app.py with have the same graph

    # Add the capture vs emissions bar-graph (each site represented)
    writeSubSectionTitle(pdf_doc, pdf_data, "Capture vs emissions graph")
    fig_capture = go.Figure()
    fig_capture.add_trace(go.Bar(name="Emissions basis", x=pdf_data.capture_df["ID"], y=pdf_data.capture_df["Emissions basis (kt/y)"], marker_color="#B6C4CF"))
    fig_capture.add_trace(go.Bar(name="Captured", x=pdf_data.capture_df["ID"], y=pdf_data.capture_df["Captured (kt/y)"], marker_color=PDF_COLORS["capture"]))
    fig_capture.update_layout(
        barmode="group",
        height=335,
        margin={"l": 50, "r": 20, "t": 35, "b": 40},
        paper_bgcolor="white",
        plot_bgcolor="white",
        yaxis={"title": "kt CO₂/year", "gridcolor": "#E2E8F0"},
        legend={"orientation": "h", "y": 1.12},
    )
    # Convert the figure to png using kaleido
    image_data_capture = fig_capture.to_image(format="png", engine="kaleido")
    # Create an io.BytesIO object which can be used by FPDF2
    image = io.BytesIO(image_data_capture)
    pdf_doc.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page

    
    writeSubSectionTitle(pdf_doc, pdf_data, "Cost position graph")
    fig_cost = pdf_data.cost_figure
    fig_cost.update_layout(    #Already defined in creating fonction but may need changes between web page & pdf
        height=335,
        margin={"l": 50, "r": 20, "t": 30, "b": 40},
        paper_bgcolor="white",
        plot_bgcolor="white",
        yaxis={"title": "€/t received at sink", "gridcolor": "#E2E8F0", "rangemode": "tozero"},
        xaxis={"title": None},
        showlegend=False,
    )
    # Convert the figure to png using kaleido
    image_data_cost = fig_cost.to_image(format="png", engine="kaleido")
    # Create an io.BytesIO object which can be used by FPDF2
    image = io.BytesIO(image_data_cost)
    pdf_doc.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page


    # Detailed data
    pdf_doc.add_page()
    writeSubSectionTitle(pdf_doc, pdf_data, "Detailed data")
    pdf_doc.set_draw_color(0, 0, 0)
    pdf_doc.set_line_width(0.3)
    headings_style = FontFace(emphasis="BOLD", color=255, fill_color=(180, 180, 180))
    
    with pdf_doc.table(
        col_widths=(6, 30, 15, 30, 20, 20),
        headings_style=headings_style,
        line_height=6,
        width=190,
    ) as table:
        # Add table header
        pdf_doc.set_font("NotoSerif", size=11)
        headerRow = table.row()
        headerRow.min_height = 8
        headerRow.cell("ID")
        headerRow.cell("Source")
        headerRow.cell("Sector")
        headerRow.cell("Capture technology")
        headerRow.cell("Calculation")
        headerRow.cell("Maturity")

        
        #Add table content
        pdf_doc.set_font("NotoSerif", size=10)
        for data_row in pdf_data.capture_df.to_dict(orient="records"):
            row = table.row()
            row.cell(str(data_row["ID"]))
            row.cell(str(data_row["Source"]))
            row.cell(str(data_row["Sector"]))
            row.cell(str(data_row["Capture technology"]))
            row.cell(str(data_row["Calculation"].replace("_", " ")))
            row.cell(str(data_row["Maturity"]))

    pdf_doc.ln(8)   # vertical space between tables

    with pdf_doc.table(
        col_widths=(9, 26, 22, 20, 26, 24, 22, 22, 20, 20, 18, 20, 6),
        text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
        headings_style=headings_style,
        line_height=6,
        width=190,
    ) as table:
        # Add table header
        pdf_doc.set_font("NotoSerif", size=8)
        headerRow = table.row()
        headerRow.min_height = 8
        headerRow.cell("ID")
        headerRow.cell("Emissions basis (kt/y)", align="C")
        headerRow.cell("Captured (kt/y)", align="C")
        headerRow.cell("Capture rate", align="C")
        headerRow.cell("Availability", align="C")
        headerRow.cell("Electricity (MWh/t captured)", align="C")
        headerRow.cell("Steam (GJ/t captured)", align="C")
        headerRow.cell("Cooling (GJ/t captured)", align="C")
        headerRow.cell("Solvent makeup (kg/t)", align="C")
        headerRow.cell("Wet product CO₂ (mol-%)", align="C")
        headerRow.cell("CAPEX (€m)", align="C")
        headerRow.cell("Cost (€/t product)", align="C")
        headerRow.cell("TRL", align="C")

        #Add table content
        pdf_doc.set_font("NotoSerif", size=10)
        for data_row in pdf_data.capture_df.to_dict(orient="records"):
            row = table.row()
            row.cell(str(data_row["ID"]))
            row.cell(f"{data_row['Emissions basis (kt/y)']:.1f}")
            row.cell(f"{data_row['Captured (kt/y)']:.1f}")
            row.cell(f"{(data_row['Capture rate']*100):.0f}%")
            row.cell(f"{(data_row['Availability']*100):.0f}%")
            row.cell(f"{data_row['Electricity (MWh/t captured)']:.3f}")
            row.cell(f"{data_row['Steam (GJ/t captured)']:.2f}")
            row.cell(f"{data_row['Cooling (GJ/t captured)']:.2f}")
            row.cell(f"{data_row['Solvent makeup (kg/t)']:.2f}")
            row.cell(f"{data_row['Wet product CO₂ (mol-%)']:.3f}")
            row.cell(f"{data_row['CAPEX (€m)']:.1f}")
            row.cell(f"{data_row['Cost (€/t product)']:.1f}")
            row.cell(str(data_row["TRL"]))

    
    # Table results description and precisions
    pdf_doc.set_font("NotoSerif", "", size=11)
    with pdf_doc.offset_rendering() as dummy:
        my_html = """
            <p align="justify">
            <u><font size="12">How the capture result is calculated:</font></u>
            </p>

            <p align="justify">
            <b>Captured CO₂ = emissions basis × capturable fraction × capture rate × annual availability.</b>
            </p>
            
            <p align="justify">
            For MEA, the reboiler duty is the sum of reaction heat, residual sensible heat after the rich/lean exchanger,
            water vaporisation and heat loss.
            </p>

            <p align="justify">
            Blower and pump work are calculated from gas/solvent flow. Solvent degradation responds to O₂ and SOₓ.
            </p>

            <p align="justify">
            Cryogenic, oxyfuel and DMX routes use their own configured process families; MEA equations are not applied to them.
            </p>
            """
        dummy.write_html(my_html)

        if dummy.page_break_triggered:
            pdf_doc.add_page()

        pdf_doc.write_html(my_html)


def generate_pdf_section_purification(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the purification part of the STICH reporting """
    print(f"[PDF] Purification generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Purification section")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    pdf_doc.write_html(
        """
        <p align="justify">
        <b>What happen here::</b>
        captured gas is dehydrated, polished for key impurities and compressed to the 110 bar pipeline inlet. Recovery losses, power, CAPEX and OPEX are accounted independently from capture.
        </p>
        """
    )    
    pdf_doc.ln(8)

    # General metrics (purification)
    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )
    kpis_purification = [
        (
            "Purification feed",
            f"{(pdf_data.summary['total_captured_before_purification_tpy'] / 1e6):.2f} Mt/y"
        ),
        (
            "Pipeline product",
            f"{(pdf_data.summary['total_purified_co2_tpy'] / 1e6):.2f} Mt/y"
        ),
        (
            "Recovery loss",
            f"{(pdf_data.summary['total_purification_loss_tpy'] / 1e3):.1f} kt/y"
        ),
        (
            "Purification cost",
            f"€{pdf_data.summary['purification_cost_eur_per_t_received']:.1f}/t"
        ),
    ]

    with pdf_doc.table(
        align="LEFT",
        col_widths=(50, 40, 80),
        text_align=("LEFT", "LEFT", "LEFT"),
        width=190,
        line_height=5,
        headings_style=headings_style,
    ) as table:

        pdf_doc.set_font("NotoSerif", "", 11)
        header = table.row()
        header.cell("Indicator")
        header.cell("Value")

        for label, value in kpis_purification:
            pdf_doc.set_font("NotoSerif", "", 11)
            row = table.row()
            row.cell(label)
            pdf_doc.set_font("NotoSerif", "B", 11)
            row.cell(value)

    pdf_doc.ln(5)


    pdf_doc.set_draw_color(0, 0, 0)
    pdf_doc.set_line_width(0.3)
    headings_style = FontFace(emphasis="BOLD", color=255, fill_color=(180, 180, 180))
    
    # ==========================================================
    # Table 1 : General purification information
    # ==========================================================
    with pdf_doc.table(
        col_widths=(8, 35, 45, 28, 28, 33, 16),
        text_align=("LEFT", "LEFT", "LEFT", "LEFT", "CENTER", "CENTER", "CENTER"),
        headings_style=headings_style,
        line_height=5,
        width=190,
    ) as table:

        pdf_doc.set_font("NotoSerif", size=9)

        headerRow = table.row()
        headerRow.min_height = 8
        headerRow.cell("ID")
        headerRow.cell("Source")
        headerRow.cell("Purification technology")
        headerRow.cell("Method", align="C")
        headerRow.cell("Selected target benchmark")
        headerRow.cell("Achieved-product benchmark")
        headerRow.cell("Safety screen")

        pdf_doc.set_font("NotoSerif", size=10)

        for data_row in pdf_data.purification_df.to_dict(orient="records"):
            row = table.row()
            row.cell(str(data_row["ID"]))
            row.cell(str(data_row["Source"]))
            row.cell(str(data_row["Purification technology"]))
            row.cell(str(data_row["Method"]))
            row.cell(str(data_row["Selected-target benchmark"]))
            row.cell(str(data_row["Achieved-product benchmark"]))
            row.cell(str(data_row["Safety screen"]))

    pdf_doc.ln(8)

    # ==========================================================
    # Table 2 : Product quality and safety
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_doc_table2:
        with pdf_doc_table2.table(
            col_widths=(10, 26, 24, 24, 21, 25, 21, 25, 19, 19, 19, 19),
            text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            num_heading_rows=3,
            width=190,
        ) as table:

            pdf_doc_table2.set_font("NotoSerif", size=9)

            headerRow = table.row()
            headerRow.min_height = 5
            headerRow.cell("ID", rowspan=3)
            headerRow.cell("Captured feed", rowspan=2, align="C")
            headerRow.cell("Product", rowspan=2, align="C")
            headerRow.cell("Recovery", rowspan=2, align="C")
            headerRow.cell("CO₂", colspan=2, align="C")
            headerRow.cell("H₂O", colspan=2, align="C")
            headerRow.cell("O₂", rowspan=2, align="C")
            headerRow.cell("NOₓ", rowspan=2, align="C")
            headerRow.cell("SOₓ", rowspan=2, align="C")
            headerRow.cell("CO", rowspan=2, align="C")

            headerRow2 = table.row()
            headerRow2.min_height = 5
            headerRow2.cell("Target", align="C")
            headerRow2.cell("Achieved", align="C")
            headerRow2.cell("Target", align="C")
            headerRow2.cell("Achieved", align="C")

            headerRow3_units = table.row()
            headerRow3_units.min_height = 5
            headerRow3_units.cell("[kt/y]", align="C")
            headerRow3_units.cell("[kt/y]", align="C")
            headerRow3_units.cell("[%]", align="C")
            # CO₂
            headerRow3_units.cell("[mol-%]", align="C")
            headerRow3_units.cell("[mol-%]", align="C")
            # H₂O
            headerRow3_units.cell("[ppmv]", align="C")
            headerRow3_units.cell("[ppmv]", align="C")
            # O₂
            headerRow3_units.cell("[ppmv]", align="C")
            # NOₓ
            headerRow3_units.cell("[ppmv]", align="C")
            # SOₓ
            headerRow3_units.cell("[ppmv]", align="C")
            # CO
            headerRow3_units.cell("[ppmv]", align="C")


            pdf_doc_table2.set_font("NotoSerif", size=9)

            for data_row in pdf_data.purification_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["ID"]))
                row.cell(f'{data_row["Captured feed (kt/y)"]:.1f}')
                row.cell(f'{data_row["Product (kt/y)"]:.1f}')
                row.cell(f'{data_row["Recovery"]:.1%}')
                row.cell(f'{data_row["Target CO₂ (mol-%)"]:.3f}')
                row.cell(f'{data_row["Achieved CO₂ (mol-%)"]:.3f}')
                row.cell(f'{data_row["Target H₂O (ppmv)"]:.1f}')
                row.cell(f'{data_row["Achieved H₂O (ppmv)"]:.1f}')
                row.cell(f'{data_row["O₂ (ppmv)"]:.1f}')
                row.cell(f'{data_row["NOₓ (ppmv)"]:.1f}')
                row.cell(f'{data_row["SOₓ (ppmv)"]:.1f}')
                row.cell(f'{data_row["CO (ppmv)"]:.1f}')

    pdf_doc.ln(8)


    # ==========================================================
    # Table 3 : Product quality and safety flags
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_doc_table3:
        with pdf_doc_table3.table(
            col_widths=(8, 30, 150),
            headings_style=headings_style,
            line_height=4.5,
            width=190,
        ) as table:

            pdf_doc_table3.set_font("NotoSerif", size=9)

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("ID")
            headerRow.cell("Safety screen")
            headerRow.cell("Safety / quality flags")

            pdf_doc_table3.set_font("NotoSerif", size=9)

            for data_row in pdf_data.purification_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["ID"]))
                row.cell(str(data_row["Safety screen"]))
                row.cell(str(data_row["Safety / quality flags"]))

    pdf_doc.ln(8)

    # ==========================================================
    # Table 4 : Energy and economics
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_doc_table4:
        with pdf_doc_table4.table(
            col_widths=(8, 35, 28, 34, 24, 24, 20, 20),
            text_align=("LEFT", "LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            num_heading_rows=2,
            line_height=4.5,
            width=190,
        ) as table:

            pdf_doc_table4.set_font("NotoSerif", size=9)

            headerRow = table.row()
            headerRow.min_height = 5
            headerRow.cell("ID", rowspan=2)
            headerRow.cell("Source", rowspan=2)
            headerRow.cell("Electricity", align="C")
            headerRow.cell("Compression elec.", align="C")
            headerRow.cell("Thermal", align="C")
            headerRow.cell("Cooling", align="C")
            headerRow.cell("Cost", align="C")
            headerRow.cell("CAPEX", align="C")

            headerRow2_Units = table.row()
            headerRow2_Units.min_height = 5
            headerRow2_Units.cell("[MWh/t product]", align="C")
            headerRow2_Units.cell("[MWh/t product]", align="C")
            headerRow2_Units.cell("[MWh/t product]", align="C")
            headerRow2_Units.cell("[MWh/t product]", align="C")
            headerRow2_Units.cell("[€/t product]", align="C")
            headerRow2_Units.cell("[€m]", align="C")

            pdf_doc_table4.set_font("NotoSerif", size=9)

            for data_row in pdf_data.purification_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["ID"]))
                row.cell(str(data_row["Source"]))
                row.cell(f'{data_row["Electricity (MWh/t product)"]:.3f}')
                row.cell(f'{data_row["Compression electricity (MWh/t)"]:.3f}')
                row.cell(f'{data_row["Thermal (MWh/t product)"]:.3f}')
                row.cell(f'{data_row["Cooling (MWh/t product)"]:.3f}')
                row.cell(f'{data_row["Cost (€/t product)"]:.1f}')
                row.cell(f'{data_row["CAPEX (€m)"]:.1f}')

    pdf_doc.ln(8)

    
    # ==========================================================
    # Table 5 : Connected stage handoff and balance checks
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_doc_table5:
        with pdf_doc_table5.table(
            col_widths=(8, 22, 12, 12, 12, 12, 12, 23, 20),
            text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            num_heading_rows=3,
            width=190,
        ) as table:

            pdf_doc_table5.set_font("NotoSerif", size=9)

            headerRow = table.row()
            headerRow.min_height = 5
            headerRow.cell("ID", rowspan=2, align="C")
            headerRow.cell("Capture\nwet-product CO₂", rowspan=2, align="C")
            headerRow.cell("Feed", colspan=3, align="C")
            headerRow.cell("Product CO₂", rowspan=2, colspan=2, align="C")
            headerRow.cell("Purification loss", rowspan=2, align="C")
            headerRow.cell("Balance error", rowspan=2, align="C")

            headerRow2 = table.row()
            headerRow2.min_height = 5
            headerRow2.cell("CO₂", colspan=2, align="C")
            headerRow2.cell("H₂O", align="C")

            headerRowUnit = table.row()
            headerRowUnit.min_height = 5
            headerRowUnit.cell("Units:")
            headerRowUnit.cell("[kt/y]", align="C")
            headerRowUnit.cell("[kt/y]", align="C")
            headerRowUnit.cell("[mol-%]", align="C")
            headerRowUnit.cell("[mol-%]", align="C")
            headerRowUnit.cell("[kt/y]", align="C")
            headerRowUnit.cell("[mol-%]", align="C")
            headerRowUnit.cell("[kt/y]", align="C")
            headerRowUnit.cell("")


            pdf_doc_table5.set_font("NotoSerif", size=9)

            for data_row in pdf_data.handoff_rows:
                row = table.row()
                row.cell(str(data_row["ID"]))
                row.cell(f'{data_row["Capture wet-product CO₂ (kt/y)"]:.1f}')
                row.cell(f'{data_row["Purification feed CO₂ (kt/y)"]:.1f}')
                row.cell(f'{data_row["Feed CO₂ (mol-%)"]:.1f}')
                row.cell(f'{data_row["Feed H₂O (mol-%)"]:.1f}')
                row.cell(f'{data_row["Product CO₂ (kt/y)"]:.1f}')
                row.cell(f'{data_row["Product CO₂ (mol-%)"]:.2f}')
                row.cell(f'{data_row["Purification loss (kt/y)"]:.2f}')
                row.cell(f'{data_row["Balance error"]:.2E}')

    pdf_doc.ln(8)


def generate_pdf_section_ProductQualityScreen(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the product quality screen part of the STICH reporting """
    print(f"[PDF] Product quality screen generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Product quality screen")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    pdf_doc.multi_cell(0, 5, f"The dashboard checks 6 of 27 components in the selected public cargo benchmark (22% coverage). Passing this screen is not a substitute for a complete compositional assay, a Dunkerque pipeline specification or a shipper agreement.", 
                   new_x="LMARGIN", new_y="NEXT")
    pdf_doc.ln(8)

    
    pdf_doc.set_draw_color(0, 0, 0)
    pdf_doc.set_line_width(0.3)
    headings_style = FontFace(emphasis="BOLD", color=255, fill_color=(180, 180, 180))
    
    with pdf_doc.table(
        col_widths=(45, 25, 25, 30, 40),
        text_align=("LEFT", "RIGHT", "LEFT", "LEFT", "LEFT"),
        headings_style=headings_style,
        line_height=4.5,
        width=190,
    ) as table:

        pdf_doc.set_font("NotoSerif", size=11)
        headerRow = table.row()
        headerRow.min_height = 10
        headerRow.cell("Component")
        headerRow.cell("Requirement")
        # headerRow.cell("Limit")
        headerRow.cell("Unit")
        headerRow.cell("Model status")
        headerRow.cell("Validation")

        pdf_doc.set_font("NotoSerif", size=11)
        for limit in pdf_data.inputs.reference_product_limits:
            row = table.row()
            row.cell(str(limit.component))
            row.cell(f"> {str(limit.limit_value)}" if limit.limit_type == "minimum" else f"< {str(limit.limit_value)}")
            # row.cell(str(limit.limit_value))
            row.cell(str(limit.unit))
            row.cell("Screened" if limit.screened_in_model else "Assay required")
            row.cell(str(limit.validation_status))

    pdf_doc.ln(8)


def generate_pdf_section_transport(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the transport part of the STICH reporting """
    print(f"[PDF] Transport generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Transport section")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    pdf_doc.write_html(
        """
        <p align="justify">
        <b>What happen here:</b>
        pipeline-quality CO₂ enters the collection network at 110 bar. The model evaluates every feasible source/sink tree without free junction nodes, aggregates branch flows and retains the least-annualized-cost feasible screening network. Density and compressibility are calculated with the Peng-Robinson equation of state from pressure, temperature and mixture composition.
        </p>
        """
    )    
    pdf_doc.ln(8)


    fig_pipeline = pdf_data.pipeline_figure
    fig_pipeline.update_layout(    #Already defined in creating fonction but may need changes between web page & pdf
        margin={"l": 50, "r": 20, "t": 30, "b": 40},
    )
    # Convert the figure to png using kaleido
    image_data_cost = fig_pipeline.to_image(format="png", engine="kaleido")
    # Create an io.BytesIO object which can be used by FPDF2
    image = io.BytesIO(image_data_cost)
    pdf_doc.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page

    
    pdf_doc.set_font("NotoSerif", "", size=11)
    route_basis_text = (
        "The route geometry is imported from GIS CSVs with straight connectors where necessary. "
        "Supplied QGIS Z values are used; missing Z values default to zero, "
        "and gaps use straight connectors. No unprovided terrain profile is inferred."
        if pdf_data.summary["transport_network_mode"] == "user_defined_trajectory"
        else "The path is an optimized screening topology, not a surveyed right-of-way."
    )
    pdf_doc.write_html(
        f"""
        <p align="justify">
        <b>Precision boundary:</b>
        {route_basis_text} Land ownership, protected areas, road/rail/water crossings, geotechnics, transient operation, fracture control and material compatibility require project engineering. The endpoint is the supplied Port of Dunkerque site; downstream terminal and storage activities are excluded.
        </p>
        """
    )    

    pdf_doc.add_page()


    # ==========================================================
    # Pipeline transport KPIs
    # ==========================================================

    diameters = [row["nominal_diameter_mm"] for row in pdf_data.result.pipeline_segments]
    max_velocity = max(
        (row["velocity_m_per_s"] for row in pdf_data.result.pipeline_segments),
        default=0.0,
    )

    min_diameter = min(diameters) if diameters else None
    max_diameter = max(diameters) if diameters else None

    pressure_margin = (pdf_data.summary["minimum_network_pressure_bar"] - pdf_data.inputs.config["transport"]["minimum_arrival_pressure_bar"])

    kpis = [
        (
            "Physical route",
            f"{pdf_data.summary['pipeline_route_length_km']:.1f} km",
        ),
        (
            "Costed / existing",
            f"{pdf_data.summary['pipeline_costed_route_length_km']:.1f} / "
            f"{pdf_data.summary['pipeline_existing_route_length_km']:.1f} km",
        ),
        (
            "Pipe sizes",
            f"DN{min_diameter:.0f}-DN{max_diameter:.0f}" if diameters else "—",
        ),
        (
            "Maximum velocity",
            f"{max_velocity:.2f} m/s",
        ),
        (
            "Minimum network pressure",
            f"{pdf_data.summary['minimum_network_pressure_bar']:.1f} bar",
        ),
        (
            "Pressure margin",
            f"{pressure_margin:+.1f} bar",
        ),
        (
            "Screened wall thickness",
            f"{pdf_data.summary['pipeline_wall_thickness_min_mm']:.1f}"
            f"-{pdf_data.summary['pipeline_wall_thickness_max_mm']:.1f} mm",
        ),
        (
            "New-project steel",
            f"{pdf_data.summary['pipeline_steel_mass_t'] / 1000:.1f} kt",
        ),
    ]

    # Transport KPI title
    writeSubSectionTitle(pdf_doc, pdf_data, "Pipeline transport KPIs")

    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )

    with pdf_doc.table(
        align="LEFT",
        col_widths=(85, 45),
        text_align=("LEFT", "CENTER"),
        width=130,
        line_height=5,
        headings_style=headings_style,
    ) as table:

        header = table.row()
        header.cell("Indicator")
        header.cell("Value")

        pdf_doc.set_font("NotoSerif", "", 11)
        for label, value in kpis:
            row = table.row()
            row.cell(label)
            row.cell(value)

    pdf_doc.ln(5)


    
    # ==========================================================
    # Table 1 : Pipeline Route & geometry
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table1:
        writeSubSectionTitle(pdf_table1, pdf_data, "Pipeline Route & geometry")
        pdf_table1.set_font("NotoSerif", "", 11)

        with pdf_table1.table(
            col_widths=(20, 12, 28, 28, 25, 22, 22, 20),
            headings_style=headings_style,
            line_height=4.5,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("Owner route")
            headerRow.cell("Seg.")
            headerRow.cell("From")
            headerRow.cell("To")
            headerRow.cell("Asset basis")
            headerRow.cell("3D route\n(km)", align="C")
            headerRow.cell("Plan route\n(km)", align="C")
            headerRow.cell("Elev. ΔZ\n(m)", align="C")

            pdf_table1.set_font("NotoSerif", size=9)
            for data_row in pdf_data.transport_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["Owner route"]), align="CENTER")
                row.cell(str(data_row["Segment"]))
                row.cell(str(data_row["From"]))
                row.cell(str(data_row["To"]))
                row.cell(str(data_row["Asset basis"]))
                row.cell(f'{data_row["3D route (km)"]:.3f}', align="RIGHT")
                row.cell(f'{data_row["Plan route (km)"]:.3f}', align="RIGHT")
                row.cell(f'{data_row["Elevation ΔZ (m)"]:+.1f}', align="RIGHT")

    pdf_doc.ln(8)

    
    # ==========================================================
    # Table 2 : Flow rate & stream composition
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table2:
        writeSubSectionTitle(pdf_table2, pdf_data, "Flow rate & stream composition")
        pdf_table2.set_font("NotoSerif", "", 11)

        with pdf_table2.table(
            col_widths=(28, 25, 25, 28, 30, 25, 25),
            text_align=("CENTER", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            num_heading_rows=2,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 5
            headerRow.cell("Owner route", rowspan=2)
            headerRow.cell("CO₂ flow", align="C")
            headerRow.cell("Total stream", align="C")
            headerRow.cell("CO₂ fraction", align="C")
            headerRow.cell("PR density", align="C")
            headerRow.cell("PR Z", align="C")
            headerRow.cell("EOS P-ref", align="C")

            headerRow2_units = table.row()
            headerRow2_units.min_height = 5
            headerRow2_units.cell("[Mt/y]", align="C")
            headerRow2_units.cell("[Mt/y]", align="C")
            headerRow2_units.cell("[%]", align="C")
            headerRow2_units.cell("[kg/m³]", align="C")
            headerRow2_units.cell("[-]", align="C")
            headerRow2_units.cell("[bar]", align="C")


            for data_row in pdf_data.transport_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["Owner route"]))
                row.cell(f'{data_row["CO₂ flow (Mt/y)"]:.3f}')
                row.cell(f'{data_row["Total stream (Mt/y)"]:.3f}')
                row.cell(f'{100 * data_row["CO₂ mass fraction"]:.1f}%')
                row.cell(f'{data_row["PR density (kg/m³)"]:.1f}')
                row.cell(f'{data_row["PR Z (-)"]:.4f}')
                row.cell(f'{data_row["EOS P-ref (bar)"]:.1f}')

    pdf_doc.ln(8)


    # ==========================================================
    # Table 3 : Pipeline sizing
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table3:
        pdf_table3.set_font("NotoSerif", "B", 12)
        writeSubSectionTitle(pdf_table3, pdf_data, "Pipeline sizing")
        pdf_table3.set_font("NotoSerif", "", 11)

        with pdf_table3.table(
            col_widths=(28, 23, 60, 20, 20, 20),
            text_align=("CENTER", "LEFT", "LEFT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("Owner route", align="C")
            headerRow.cell("Diameter", align="C")
            headerRow.cell("Material", align="C")
            headerRow.cell("Wall\n(mm)", align="C")
            headerRow.cell("Steel\n(t)", align="C")
            headerRow.cell("Velocity\n(m/s)", align="C")

            for data_row in pdf_data.transport_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["Owner route"]))
                row.cell(str(data_row["Diameter"]))
                row.cell(str(data_row["Material"]))
                row.cell(f'{data_row["Wall (mm)"]:.1f}')
                row.cell(f'{data_row["Steel (t)"]:,.0f}'.replace(",", " ")) # replace is for thousand separator
                row.cell(f'{data_row["Velocity (m/s)"]:.2f}')

    pdf_doc.ln(8)

    
    # ==========================================================
    # Table 4 : Pipeline hydraulics and cost
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table4:
        writeSubSectionTitle(pdf_table4, pdf_data, "Pipeline hydraulics and cost")
        pdf_table4.set_font("NotoSerif", "", 11)

        with pdf_table4.table(
            col_widths=(28, 25, 25, 25, 25, 20, 20),
            text_align=("CENTER", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            num_heading_rows=2,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("Owner route", rowspan=2, align="C")
            headerRow.cell("Friction ΔP", align="C")
            headerRow.cell("Elevation ΔP", align="C")
            headerRow.cell("Net ΔP", align="C")
            headerRow.cell("Minimum P", align="C")
            headerRow.cell("CAPEX", align="C")
            
            headerRow2_units = table.row()
            headerRow2_units.min_height = 5
            headerRow2_units.cell("[bar]", align="C")
            headerRow2_units.cell("[bar]", align="C")
            headerRow2_units.cell("[bar]", align="C")
            headerRow2_units.cell("[bar]", align="C")
            headerRow2_units.cell("[€m]", align="C")

            for data_row in pdf_data.transport_df.to_dict(orient="records"):
                row = table.row()
                row.cell(str(data_row["Owner route"]))
                row.cell(f'{data_row["Friction ΔP (bar)"]:.2f}')
                row.cell(f'{data_row["Elevation ΔP (bar)"]:+.2f}')
                row.cell(f'{data_row["Net ΔP (bar)"]:+.2f}')
                
                min_p = data_row["Minimum P (bar)"]
                row.cell("N/A" if pd.isna(min_p) else f"{min_p:.2f}")
                
                row.cell(f'{data_row["CAPEX (€m)"]:.1f}')

    pdf_doc.ln(8)


    pdf_doc.set_font("NotoSerif", "", size=11)
    # Use this to check if we can have all the precision in one texte group, tu avoid page break in the middle of the text
    with pdf_doc.offset_rendering() as dummy:
        if pdf_data.summary["transport_network_mode"] == "user_defined_trajectory":
            my_html= f"""
                <p align="justify">
                <b>How the network is selected:</b>
                The imported topology is fixed: the model does not shorten or reroute it. 
                Segment length is calculated from the imported X/Y/Z coordinates (Z = 0 m 
                when absent); connected 
                source flows are summed on every shared downstream segment. Diameters 
                are increased until the 2.5 m/s velocity ceiling, 85 bar minimum network 
                pressure and 120 bar design-pressure screen are satisfied.
                </p>
                """
        else:
            my_html= f"""
                <p align="justify">
                <b>How the network is selected:</b>
                The model evaluated **{pdf_data.summary['candidate_pipeline_trees_evaluated']:,} feasible network trees** for this case. 
                For every segment it uses source-specific route uplifts, Peng–Robinson density/compressibility, Darcy–Weisbach pressure loss with a Swamee–Jain friction factor, 
                standard nominal diameters, a 2.5 m/s velocity ceiling and an 85 bar minimum arrival pressure. The least annualized-cost feasible tree is retained.
                </p>
                """

        my_html2 = f"""
            <p align="justify">
            <b>Material screen:</b>
            Wall thickness uses the Barlow pressure relation at the configured 120 bar design pressure, 
            with material SMYS, a 0.72 design factor, corrosion allowance, and a 6.4 mm minimum wall. 
            The hydraulic diameter is held fixed; 35% of route CAPEX is treated as material-sensitive. 
            Fracture control, decompression, toughness, weldability, impurity corrosion, fatigue, fittings, and code-class location factors require FEED.
            </p>
            """

        # Check if we have the space to add the text, if not we add a page break before trully adding the text
        dummy.write_html(my_html)
        dummy.write_html(my_html2)

    if dummy.page_break_triggered:
        pdf_doc.add_page()

    pdf_doc.write_html(my_html)
    pdf_doc.write_html(my_html2)


def generate_pdf_section_environmental_study(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the environmental study part of the STICH reporting """
    print(f"[PDF] Environmental study generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Environmental study section")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    pdf_doc.write_html(
        """
        <p align="justify">
        <b>What happen here:</b>
        the model converts the connected engineering result into an environmental study. It combines process utilities, solvent/water/hydrogen/sorbent and annualized-equipment burdens, direct pipeline leakage, and tonne-kilometre lifecycle factors for pipeline operation and construction. It also benchmarks pipeline transport against alternative transport modes.
        </p>
        """
    )    
    pdf_doc.ln(8)


    writeSubSectionTitle(pdf_doc, pdf_data, "Environmental KPIs")

    rows = [
        ["Lifecycle net CO2 avoided",
        f"{(pdf_data.summary['environmental_lifecycle_net_avoided_co2_tpy']/ 1e6):.2f} Mt CO2/y"],

        ["Climate burden",
        f"{pdf_data.summary['environmental_total_climate_burden_tco2e_per_year']/1000:.1f} kt CO2-eq/y"],

        ["Burden intensity",
        f"{pdf_data.summary['environmental_climate_burden_kgco2e_per_t_received']:.1f} kg CO2-eq/t"],

        ["Net avoidance efficiency",
        f"{pdf_data.summary['environmental_net_avoidance_efficiency_fraction']:.1%}"],
    ]

    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )

    with pdf_doc.table(
        align="LEFT",
        col_widths=(55, 45),
        text_align=("L", "R"),
        width=100,
        line_height=5,
        headings_style=headings_style
    ) as table:

        table.row().cell("Indicator")
        table.rows[-1].cell("Value")

        pdf_doc.set_font("NotoSerif", "", 11)
        for label, value in rows:
            row = table.row()
            row.cell(label)
            row.cell(value)
    
    pdf_doc.ln(6)

    writeSubSectionTitle(pdf_doc, pdf_data, "Energy demand")

    rows = [
        [
            "Electricity",
            f"{pdf_data.summary['environmental_capture_electricity_mwh_per_year'] / 1000:.1f} GWh/y",
            f"{pdf_data.summary['environmental_purification_electricity_mwh_per_year'] / 1000:.1f} GWh/y",
        ],
        [
            "Thermal",
            f"N/A",
            f"{pdf_data.summary['environmental_purification_thermal_mwh_per_year'] / 1000:.1f} GWhth/y",
        ],
        [
            "Steam",
            f"{pdf_data.summary['environmental_capture_steam_gj_per_year'] / 1000:.1f} TJ/y",
            f"N/A",
        ],
        [
            "Cooling",
            f"{pdf_data.summary['environmental_capture_cooling_gj_per_year'] / 1000:.1f} TJ/y",
            f"{pdf_data.summary['environmental_purification_cooling_mwh_per_year'] / 1000:.1f} GWhth/y",
        ],
    ]

    pdf_doc.set_font("NotoSerif", "B", 12)
    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )

    with pdf_doc.table(
        align="LEFT",
        col_widths=(45, 50, 50),
        text_align=("L", "R", "R"),
        width=100,
        line_height=5,
        headings_style=headings_style,
    ) as table:

        table.row().cell("Indicator")
        table.rows[-1].cell("Capture")
        table.rows[-1].cell("Purification")

        pdf_doc.set_font("NotoSerif", "", 11)

        for label, capture, purification in rows:
            row = table.row()
            row.cell(label)
            row.cell(capture)
            row.cell(purification)

    pdf_doc.ln(6)



    # Add figure
    pdf_doc.set_font("NotoSerif", "B", 12)
    writeSubSectionTitle(pdf_doc, pdf_data, "Modeled annual climate-burden breakdown")
    
    pdf_doc.set_font("NotoSerif", "", 11)
    fig_env = pdf_data.env_fig
    fig_env.update_layout(    #Already defined in creating fonction but may need changes between web page & pdf
        margin={"l": 50, "r": 80, "t": 10, "b": 160},
        title={"text": ""}  # remove title from the fig to add it before using fpdf => give better resolution and constant font size with the reste of the document
    )
    # Convert the figure to png using kaleido
    image_data_cost = fig_env.to_image(format="png", engine="kaleido")
    # Create an io.BytesIO object which can be used by FPDF2
    image = io.BytesIO(image_data_cost)
    pdf_doc.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page


    pdf_doc.add_page()


    # ==========================================================
    # Table : Transport lifecycle benchmark
    # ==========================================================
    writeSubSectionTitle(pdf_doc, pdf_data, "Transport lifecycle benchmark")
    pdf_doc.set_font("NotoSerif", "", 11)
    pdf_doc.write_html(
        f"""
        <p align="justify">
        Assessment year: {pdf_data.summary['environmental_assessment_year']}. The dense-pipeline factor is compared on a tonne-kilometre basis with alternative transport modes. Pipeline construction is included only for segments marked as new/costed.", 
        </p>
        """)
    pdf_doc.ln(2)

    with pdf_doc.unbreakable() as pdf_table:

        with pdf_table.table(
            col_widths=(40, 25, 25, 25, 30),
            text_align=("LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"),
            headings_style=headings_style,
            line_height=4.5,
            num_heading_rows=2,
            width=190,
        ) as table:

            header = table.row()
            header.min_height = 5
            header.cell("Alternative mode", rowspan=2, align="C")
            header.cell("Mode", align="C")
            header.cell("Pipeline", align="C")
            header.cell("Reduction", align="C")
            header.cell("Avoided emissions", align="C")

            header_units = table.row()
            header_units.min_height = 5
            header_units.cell("[g CO₂-eq/tkm]", align="C")
            header_units.cell("[g CO₂-eq/tkm]", align="C")
            header_units.cell("[%]", align="C")
            header_units.cell("[t CO₂-eq/y]", align="C")

            for data_row in pdf_data.summary["environmental_transport_benchmarks"]:
                row = table.row()
                row.cell(str(data_row["mode"]))
                row.cell(f'{data_row["mode_gco2e_per_tkm"]:.1f}')
                row.cell(f'{data_row["pipeline_gco2e_per_tkm_including_construction"]:.1f}')
                row.cell(f'{data_row["pipeline_intensity_reduction_fraction"]:.0%}')
                row.cell(f'{data_row["avoided_transport_emissions_tco2e_per_year"]:,.0f}'.replace(",", " ")) # replace is for thousand separator

    pdf_doc.ln(8)

    writeSubSectionTitle(pdf_doc, pdf_data, "Environmental-study assumptions and limitations")
    pdf_doc.set_font("NotoSerif", "", 11)
    pdf_doc.write_html(
        f"""
        <p><b>Pipeline use-phase climate factor: </b>
        {pdf_data.summary['environmental_pipeline_use_factor_gco2e_per_tkm']:.1f} g CO₂-eq/tkm
        </p>
        <p><b>Pipeline construction factor: </b>
        {pdf_data.summary['environmental_pipeline_construction_factor_gco2e_per_tkm']:.1f} g CO₂-eq/tkm
        </p>
        <p><b>Annual transport work: </b>
        {pdf_data.summary['environmental_tonne_km_per_year'] / 1e9:.3f} billion tkm/y
        </p>
        <p><b>New-build transport work receiving construction burden: </b>
        {pdf_data.summary['environmental_newbuild_tonne_km_per_year'] / 1e9:.3f} billion tkm/y
        </p>
        <p><b>Selected pipe-material embodied carbon: </b>
        {pdf_data.summary['environmental_pipeline_material_embodied_carbon_tco2e'] / 1000:.1f} kt CO₂-eq over the material inventory
        </p>
        <p><b>Annualized material delta versus X65: </b>
        {pdf_data.summary['environmental_pipeline_material_delta_annualized_tco2e_per_year'] / 1000:.2f} kt CO₂-eq/y
        </p>
        """
    )
    pdf_doc.ln(6)
    for item in pdf_data.summary["environmental_limitations"]:
        pdf_doc.multi_cell(0, 5, f"- {item}", 
            new_x="LMARGIN", new_y="NEXT")
        pdf_doc.ln(2)
    

def generate_pdf_section_decisionLab(pdf_doc: PDF, pdf_data: PDF_REPORT_INPUT) -> None:
    """ Function to generate the decision lab part of the STICH reporting """
    print(f"[PDF] Decision lab generation section")

    pdf_doc.add_page()
    writeSectionTitle(pdf_doc, pdf_data, "Decision lab section")

    # Section description
    pdf_doc.set_font("NotoSerif", "", size=11)
    
    pdf_doc.write_html(
        """
        <p align="justify">
        <b>Management question: </b>
        which pipeline material gives the most useful balance of cost, carbon and robustness, and which assumptions move the decision most? The material comparison holds the selected topology and hydraulic diameters fixed so the trade-off remains understandable.
        </p>
        """)
    pdf_doc.ln(4)
    
    writeSubSectionTitle(pdf_doc, pdf_data, "Selected source configurations")
    
    active_rows = [row for row in pdf_data.result.source_results if row["potential_product_co2_tpy"] > 0]
    baseline_source_lookup = {
        row["source_id"]: row for row in pdf_data.baseline_result.source_results
    }
    headings_style = FontFace(
        emphasis="BOLD",
        color=255,
        fill_color=(180, 180, 180),
    )
    # ==========================================================
    # Table 1 : Technology and their efficiency
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table1:
        # pdf_table1.set_font("NotoSerif", "B", 12)
        # pdf_table1.multi_cell(0, 5, f"Pipeline Route & geometry", 
        #                 new_x="LMARGIN", new_y="NEXT")
        # pdf_table1.ln(2)
        # pdf_table1.set_font("NotoSerif", "", 11)


        with pdf_table1.table(
            col_widths=(6, 40, 15, 40, 15),
            headings_style=headings_style,
            line_height=5,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("ID", align="C")
            headerRow.cell("Capture technology")
            headerRow.cell("Capture")
            headerRow.cell("Purification technology")
            headerRow.cell("Recovery")

            pdf_table1.set_font("NotoSerif", size=11)
            for data_row in active_rows:
                row = table.row()
                row.cell(str(data_row["source_id"]))
                row.cell(str(data_row["capture_technology"]))
                row.cell(f"{(data_row["capture_rate"] * 100):.1f}%", align="C")
                row.cell(str(data_row["purification_train"]))
                row.cell(f"{(data_row["purification_recovery"] * 100):.1f}%", align="C")

    pdf_doc.ln(8)

    # ==========================================================
    # Table 2 : Target quality
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table2:
        # pdf_table1.set_font("NotoSerif", "B", 12)
        # pdf_table1.multi_cell(0, 5, f"Pipeline Route & geometry", 
        #                 new_x="LMARGIN", new_y="NEXT")
        # pdf_table1.ln(2)

        pdf_table1.set_font("NotoSerif", "", 11)
        with pdf_table2.table(
            col_widths=(10, 20, 20, 20, 20, 20, 30, 40),
            text_align=("L", "C", "C", "C", "C", "R", "R", "R", "R"),
            headings_style=headings_style,
            num_heading_rows=2,
            line_height=5,
            width=190,
        ) as table:
            """Table using 2 ligne header"""
            headerRow1 = table.row()
            # headerRow1.min_height = 10
            headerRow1.cell("ID", rowspan=2, align="C")
            headerRow1.cell("CO₂ (mol-%)", colspan=2, align="C")
            headerRow1.cell("H₂O (ppmv)", colspan=2, align="C")
            headerRow1.cell("Product\n(kt/y)", rowspan=2, align="C")
            headerRow1.cell("Δ product vs default\n(kt/y)", rowspan=2, align="C")
            headerRow1.cell("Source process burden\n(kt CO₂-eq/y)", rowspan=2, align="C")
            
            headerRow2 = table.row()
            # headerRow2.min_height = 10
            headerRow2.cell("Target", align="C")
            headerRow2.cell("Achieved", align="C")
            headerRow2.cell("Target", align="C")
            headerRow2.cell("Achieved", align="C")

            pdf_table1.set_font("NotoSerif", size=11)
            for data_row in active_rows:
                row = table.row()
                row.cell(str(data_row["source_id"]))
                row.cell(f"{data_row['target_product_co2_mol_pct']:.3f}")
                row.cell(f"{data_row['product_co2_mol_pct']:.3f}")
                row.cell(f"{data_row['target_product_h2o_ppmv']:.1f}")
                row.cell(f"{data_row['product_h2o_ppmv']:.1f}")
                row.cell(f"{data_row['allocated_product_co2_tpy'] / 1000.0:.1f}")
                row.cell(f"{((data_row["allocated_product_co2_tpy"] - baseline_source_lookup[data_row["source_id"]]["allocated_product_co2_tpy"])/ 1000.0):.1f}")
                row.cell(f"{(data_row["source_process_lifecycle_emissions_tpy"] / 1000.0):.1f}")

    pdf_doc.ln(8)
    
    # ==========================================================
    # Table 3 : 
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table3:
        # pdf_table3.set_font("NotoSerif", "B", 12)
        # pdf_table3.multi_cell(0, 5, f"Pipeline Route & geometry", 
        #                 new_x="LMARGIN", new_y="NEXT")
        # pdf_table3.ln(2)
        # pdf_table3.set_font("NotoSerif", "", 11)

        with pdf_table3.table(
            col_widths=(6, 50, 50, 15, 15),
            text_align=("L", "C", "C", "L", "L"),
            headings_style=headings_style,
            line_height=5,
            width=190,
        ) as table:

            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("ID", align="C")
            headerRow.cell("Capture + purification cost\n(€/t product)", align="C")
            headerRow.cell("Δ source cost vs default\n(€/t)", align="C")
            headerRow.cell("Quality")
            headerRow.cell("Safety")

            pdf_table3.set_font("NotoSerif", size=11)
            for data_row in active_rows:
                row = table.row()
                row.cell(str(data_row["source_id"]))
                row.cell(f"{(data_row["capture_cost_eur_per_t_product"] + data_row["purification_cost_eur_per_t_product"]):.1f}")
                source_cost_vs_default = (data_row["capture_cost_eur_per_t_product"]
                    + data_row["purification_cost_eur_per_t_product"]
                    - baseline_source_lookup[data_row["source_id"]]["capture_cost_eur_per_t_product"]
                    - baseline_source_lookup[data_row["source_id"]]["purification_cost_eur_per_t_product"])
                row.cell(f"{source_cost_vs_default:.1f}%")
                row.cell(str(data_row["receiver_quality_status"]))
                row.cell(str(data_row["process_safety_screen_status"]))
    pdf_doc.ln(8)
    
    # ==========================================================
    # Graph 1 : 
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_graph1:
        writeSubSectionTitle(pdf_graph1, pdf_data, "Pipeline material trade-off · lower-left is preferable")
        pdf_graph1.set_font("NotoSerif", "", 11)

        
        material_fig = pdf_data.material_fig
        material_fig.update_layout(    #Already defined in creating fonction but may need changes between web page & pdf
            margin={"l": 50, "r": 50, "t": 10, "b": 50},
            title={"text": ""}  # remove title from the fig to add it before using fpdf => give better resolution and constant font size with the reste of the document 
        )
        # Convert the figure to png using kaleido
        image_data_cost = material_fig.to_image(format="png", engine="kaleido")
        # Create an io.BytesIO object which can be used by FPDF2
        image = io.BytesIO(image_data_cost)
        pdf_graph1.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page

    pdf_doc.ln(8)


    columns = [
        "Material",
        "SMYS (MPa)",
        "Wall min (mm)",
        "Wall max (mm)",
        "Steel (t)",
        "Material carbon (t CO₂-eq)",
        "Pipeline CAPEX (€m)",
        "Chain cost (€/t received)",
        "Chain cost (€/t avoided)",
        "Annual value headroom (€m/y)",
        "Simple payback (y)",
    ]


    # ==========================================================
    # Table 4 : 
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_table4:
        # pdf_table4.set_font("NotoSerif", "B", 12)
        # pdf_table4.multi_cell(0, 5, f"Pipeline Route & geometry", 
        #                 new_x="LMARGIN", new_y="NEXT")
        # pdf_table4.ln(2)
        # pdf_table4.set_font("NotoSerif", "", 11)

        with pdf_table4.table(
            col_widths=(20, 5, 5, 5, 5, 5),
            text_align=("L", "R", "R", "R", "R", "R"),
            headings_style=headings_style,
            num_heading_rows=2,
            line_height=5,
            width=190,
        ) as table:

            pdf_table4.set_font("NotoSerif", size=9)
            headerRow = table.row()
            headerRow.min_height = 5
            headerRow.cell("Material", rowspan=2, align="C")
            headerRow.cell("SMYS", align="C")
            headerRow.cell("Wall min", align="C")
            headerRow.cell("Wall max", align="C")
            headerRow.cell("Steel", align="C")
            headerRow.cell("Material carbon", align="C")
            
            headerRow2_units = table.row()
            headerRow2_units.min_height = 5
            headerRow2_units.cell("[MPa]", align="C")
            headerRow2_units.cell("[mm]", align="C")
            headerRow2_units.cell("[mm]", align="C")
            headerRow2_units.cell("[t]", align="C")
            headerRow2_units.cell("[t CO₂-eq]", align="C")

            pdf_table4.set_font("NotoSerif", size=11)
            for _, row_data in pdf_data.display_comparison[columns].iterrows():
                row = table.row()
                row.cell(str(row_data["Material"]))
                row.cell(f"{row_data['SMYS (MPa)']:.0f}")
                row.cell(f"{row_data['Wall min (mm)']:.2f}")
                row.cell(f"{row_data['Wall max (mm)']:.2f}")
                row.cell(f"{row_data['Steel (t)']:.0f}")
                row.cell(f"{row_data['Material carbon (t CO₂-eq)']:.1f}")
        pdf_table4.ln(8)

    
    # ==========================================================
    # Table 5 : 
    # ==========================================================
        # pdf_table4.set_font("NotoSerif", "B", 12)
        # pdf_table4.multi_cell(0, 5, f"Pipeline Route & geometry", 
        #                 new_x="LMARGIN", new_y="NEXT")
        # pdf_table4.ln(2)
        # pdf_table4.set_font("NotoSerif", "", 11)

        with pdf_table4.table(
            col_widths=(20, 5, 5, 5, 5, 5),
            text_align=("L", "R", "R", "R", "R", "R"),
            headings_style=headings_style,
            line_height=5,
            width=190,
        ) as table:

            pdf_table4.set_font("NotoSerif", size=9)
            headerRow = table.row()
            headerRow.min_height = 10
            headerRow.cell("Material", align="C")
            headerRow.cell("Pipeline CAPEX\n[€m]", align="C")
            headerRow.cell("Chain cost\n[€/t received]", align="C")
            headerRow.cell("Chain cost\n[€/t avoided]", align="C")
            headerRow.cell("Annual value headroom\n[€m/y]", align="C")
            headerRow.cell("Simple payback\n[y]", align="C")

            pdf_table4.set_font("NotoSerif", size=11)
            for _, row_data in pdf_data.display_comparison[columns].iterrows():
                row = table.row()
                row.cell(str(row_data["Material"]))
                row.cell(f"{row_data['Pipeline CAPEX (€m)']:.1f}")
                row.cell(f"{row_data['Chain cost (€/t received)']:.2f}")
                row.cell(f"{row_data['Chain cost (€/t avoided)']:.2f}")
                row.cell(f"{row_data['Annual value headroom (€m/y)']:.2f}")
                row.cell(f"{row_data['Simple payback (y)']:.1f}" if not pd.isna(row_data['Simple payback (y)']) else 'N/A')
    pdf_doc.ln(8)
    
    # ==========================================================
    # Graph 2 : 
    # ==========================================================
    with pdf_doc.unbreakable() as pdf_graph2:
        writeSubSectionTitle(pdf_graph2, pdf_data, "One-at-a-time cost exposure for a ±20% input change")
        pdf_graph2.set_font("NotoSerif", "", 11)

        
        sensitivity_fig = pdf_data.sensitivity_fig
        sensitivity_fig.update_layout(    #Already defined in creating fonction but may need changes between web page & pdf
            margin={"l": 150, "r": 120, "t": 10, "b": 50},
            title={"text": ""}  # remove title from the fig to add it before using fpdf => give better resolution and constant font size with the reste of the document 
        )
        # Convert the figure to png using kaleido
        image_data_cost = sensitivity_fig.to_image(format="png", engine="kaleido")
        # Create an io.BytesIO object which can be used by FPDF2
        image = io.BytesIO(image_data_cost)
        pdf_graph2.image(image, w=pdf_doc.epw)  # Width of the image is equal to the width of the page
    pdf_doc.ln(8)



# ==========================================================
# Main for PDF generation
# ==========================================================
def generate_pdf_report(pdf_data : PDF_REPORT_INPUT) -> bytes:
    """ Main function to call to generate the STICH reporting """
    """ Return the pdf to a byte format, ready to be printed / donwload ..."""
    print(f"[PDF] Reporting generation")
    
    # Instantiation of inherited class
    pdf_doc = PDF()
    
    # Set FONT to NotoSerif to support (CO)₂ ₃ ₄ (subscripts) and ² ³ (superscripts)
    pdf_doc.add_font(
        family="NotoSerif",
        style="",
        fname=r"ressources\NotoSerif-Regular.ttf"
    )

    pdf_doc.add_font(
        family="NotoSerif",
        style="B",
        fname=r"ressources\NotoSerif-Bold.ttf"
    )

    pdf_doc.add_font(
        family="NotoSerif",
        style="I",
        fname=r"ressources\NotoSerif-Italic.ttf"
    )

    pdf_doc.add_font(
        family="NotoSerif",
        style="BI",
        fname=r"ressources\NotoSerif-BoldItalic.ttf"
    )
    pdf_doc.set_font("NotoSerif", size=11)

    
    # Setup meta datas & header / footer
    pdf_doc.set_subject("Modelisation STICH")
    pdf_doc.set_title(f"Northern France CO₂ chain\n{pdf_data.scenarioLabel}")
    pdf_doc.set_author("Akkodis Research - STICH Project")
    pdf_doc.set_creation_date(datetime.now())
    
    pdf_doc.add_page()
    # reserve 1st page for summary (TOC=Table of Contents)
    toc_page = pdf_doc.page_no()
    
    pdf_doc.insert_toc_placeholder(
        render_toc_function=TableOfContents().render_toc,
        pages=1
    )
    
    # Generation of each sub-part of the report (capture, purification, transport, etc.)
    generate_pdf_section_overview(pdf_doc, pdf_data)
    generate_pdf_section_capture(pdf_doc, pdf_data)
    generate_pdf_section_purification(pdf_doc, pdf_data)
    generate_pdf_section_ProductQualityScreen(pdf_doc, pdf_data)
    generate_pdf_section_transport(pdf_doc, pdf_data)
    generate_pdf_section_environmental_study(pdf_doc, pdf_data)
    generate_pdf_section_decisionLab(pdf_doc, pdf_data)

    # Generate the final PDF file
    print(f"[PDF] Fin reporting generation")
    return bytes(pdf_doc.output())






