"""Streamlit dashboard for EduPro course demand and revenue analysis."""

from pathlib import Path
import sys

import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "src"
sys.path.insert(0, str(SOURCE_DIR))

from modeling import fit_all
from pipeline import audit, prepare, read_bundled, read_workbook
from privacy import mask_contact_fields, mask_user_identifiers


REQUIRED_SHEETS = ["Users", "Teachers", "Courses", "Transactions"]
TABLE_OPTIONS = [
    "Teachers",
    "Courses",
    "Transactions",
    "Course-level features",
]


def load_project_sheets(upload):
    """Load the uploaded workbook or the repository's bundled workbook."""
    if upload is not None:
        return read_workbook(upload)
    return read_bundled(ROOT / "data")


def render_integrity_check(sheets):
    """Display source-sheet audit results and stop if required sheets are absent."""
    st.subheader("Data integrity check")
    st.dataframe(audit(sheets), use_container_width=True, hide_index=True)

    missing_sheets = [
        sheet_name
        for sheet_name in REQUIRED_SHEETS
        if sheet_name not in sheets
    ]
    if missing_sheets:
        st.warning(
            "Full analysis needs these source sheets: "
            + ", ".join(missing_sheets)
            + ". No records were fabricated. Upload the original workbook "
            "containing all four sheets."
        )
        st.stop()


def render_summary_metrics(result):
    """Display high-level counts and recorded revenue."""
    users = result["users"]
    teachers = result["teachers"]
    courses = result["courses"]
    transactions = result["transactions"]
    audit_info = result["audit_info"]

    columns = st.columns(4)
    columns[0].metric("Users", f"{len(users):,}")
    columns[1].metric("Teachers", f"{len(teachers):,}")
    columns[2].metric("Courses", f"{len(courses):,}")
    columns[3].metric("Transactions", f"{len(transactions):,}")

    columns = st.columns(4)
    columns[0].metric(
        "Recorded enrollments",
        f"{transactions.TransactionID.nunique():,}",
    )
    columns[1].metric(
        "Recorded revenue",
        f"{transactions.Amount.sum(min_count=1):,.2f}",
    )
    columns[2].metric(
        "Categories",
        f"{courses.CourseCategory.nunique():,}",
    )
    columns[3].metric(
        "Unmatched course rows",
        f"{audit_info['unmatched_course_rows']:,}",
    )


def render_overview(monthly, category):
    """Render historical enrollment and revenue summaries."""
    left, right = st.columns(2)

    with left:
        enrollment_chart = px.bar(
            category.sort_values("EnrollmentCount", ascending=False),
            x="CourseCategory",
            y="EnrollmentCount",
            title="Recorded enrollments by category",
        )
        st.plotly_chart(enrollment_chart, use_container_width=True)

    with right:
        revenue_chart = px.bar(
            category.sort_values("CourseRevenue", ascending=False),
            x="CourseCategory",
            y="CourseRevenue",
            title="Recorded revenue by category",
        )
        st.plotly_chart(revenue_chart, use_container_width=True)

    if not monthly.empty:
        monthly_chart = px.line(
            monthly,
            x="Month",
            y="Revenue",
            markers=True,
            title="Historical monthly revenue",
        )
        st.plotly_chart(monthly_chart, use_container_width=True)


def render_course_analysis(course_features):
    """Render course-level demand and revenue comparisons."""
    st.info("These are historical totals, not future predictions.")

    demand_chart = px.scatter(
        course_features,
        x="EnrollmentCount",
        y="CourseRevenue",
        color="CourseCategory",
        hover_name="CourseName",
        title="Course demand vs revenue",
    )
    st.plotly_chart(demand_chart, use_container_width=True)

    display_columns = [
        "CourseID",
        "CourseName",
        "CourseCategory",
        "CourseType",
        "CourseLevel",
        "CoursePrice",
        "EnrollmentCount",
        "CourseRevenue",
        "RevenuePerEnrollment",
    ]
    course_table = course_features[display_columns].sort_values(
        "CourseRevenue",
        ascending=False,
    )
    st.dataframe(course_table, use_container_width=True, hide_index=True)


def render_categories(category):
    """Render category summaries and average course ratings."""
    st.dataframe(category, use_container_width=True, hide_index=True)

    rating_chart = px.bar(
        category,
        x="CourseCategory",
        y="AverageCourseRating",
        title="Average course rating by category",
    )
    st.plotly_chart(rating_chart, use_container_width=True)


def render_model_comparison(transactions, courses):
    """Run and display the chronological three-month forecast backtest."""
    st.warning(
        "This is a chronological historical backtest, not a guarantee of "
        "future performance. The latest 3 months are held out; prior-month "
        "transaction history is used as the baseline."
    )

    if st.button("Run chronological forecast backtest"):
        try:
            with st.spinner(
                "Building monthly course history and evaluating holdout months..."
            ):
                scores = fit_all(transactions, courses, test_months=3)

            st.dataframe(scores, use_container_width=True, hide_index=True)
            st.download_button(
                "Download chronological backtest CSV",
                scores.to_csv(index=False).encode(),
                "chronological_backtest.csv",
                "text/csv",
            )
        except Exception as error:
            st.error(f"Forecast backtest failed: {error}")

    st.markdown(
        "Models: Ridge, Random Forest and HistGradientBoosting. "
        "Metrics: MAE, RMSE and WAPE. Each is compared with a naive "
        "previous-month baseline. Historical totals elsewhere in the app "
        "remain descriptive, not forecasts."
    )


def render_data_audit(audit_info):
    """Display data-quality findings without silently dropping source records."""
    st.json(audit_info)
    st.markdown(
        "Unmatched IDs and invalid records are reported; source records "
        "are not silently discarded."
    )


def render_data_explorer(teachers, courses, transactions, course_features):
    """Display selected data with personal fields masked before export."""
    selected_name = st.selectbox("Choose a table", TABLE_OPTIONS)
    available_tables = {
        "Teachers": teachers,
        "Courses": courses,
        "Transactions": transactions,
        "Course-level features": course_features,
    }
    selected_table = available_tables[selected_name]

    safe_table = mask_contact_fields(selected_table)
    if selected_name == "Transactions":
        safe_table = mask_user_identifiers(safe_table)

    st.dataframe(safe_table, use_container_width=True, hide_index=True)
    filename = selected_name.lower().replace(" ", "_") + ".csv"
    st.download_button(
        "Download selected table CSV (personal fields masked)",
        safe_table.to_csv(index=False).encode(),
        filename,
        "text/csv",
    )


def main():
    """Build and run the EduPro dashboard."""
    st.set_page_config(
        page_title="EduPro Demand & Revenue",
        page_icon="📚",
        layout="wide",
    )
    st.title("📚 EduPro | Course Demand & Revenue Intelligence")
    st.caption(
        "Portfolio demonstration. The bundled Users table contains "
        "generated synthetic placeholders and is not exposed as row-level "
        "data. Transaction exports omit UserID; teacher names and contact "
        "fields are masked."
    )

    upload = st.sidebar.file_uploader(
        "Upload original EduPro workbook (.xlsx)",
        type=["xlsx"],
    )

    try:
        sheets = load_project_sheets(upload)
    except Exception as error:
        st.error(f"Workbook could not be read: {error}")
        st.stop()

    render_integrity_check(sheets)

    try:
        result = prepare(sheets)
    except Exception as error:
        st.error(str(error))
        st.stop()

    render_summary_metrics(result)

    tabs = st.tabs(
        [
            "Overview",
            "Course analysis",
            "Categories",
            "Model comparison",
            "Data audit",
            "Explore data",
        ]
    )

    with tabs[0]:
        render_overview(result["monthly"], result["category"])

    with tabs[1]:
        render_course_analysis(result["course_features"])

    with tabs[2]:
        render_categories(result["category"])

    with tabs[3]:
        render_model_comparison(result["transactions"], result["courses"])

    with tabs[4]:
        render_data_audit(result["audit_info"])

    with tabs[5]:
        render_data_explorer(
            result["teachers"],
            result["courses"],
            result["transactions"],
            result["course_features"],
        )


if __name__ == "__main__":
    main()
