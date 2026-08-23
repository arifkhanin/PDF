"""
PDF Utility - Split and Merge PDFs
------------------------------------
Run locally (acts like a desktop app, opens in your browser):
    streamlit run app.py

Deploy to the web: see README.md
"""

import io
from pathlib import Path

import streamlit as st
from pypdf import PdfReader, PdfWriter
import pypdfium2 as pdfium

try:
    from streamlit_sortables import sort_items
    SORTABLES_AVAILABLE = True
except ImportError:
    SORTABLES_AVAILABLE = False


st.set_page_config(page_title="PDF Utility - Split & Merge", page_icon="📄", layout="wide")


# ----------------------------- Helper functions -----------------------------

def render_page_thumbnail(pdf_bytes: bytes, page_index: int, scale: float = 0.35):
    """Render a single PDF page to a PIL image for preview."""
    pdf = pdfium.PdfDocument(pdf_bytes)
    page = pdf[page_index]
    bitmap = page.render(scale=scale)
    pil_image = bitmap.to_pil()
    pdf.close()
    return pil_image


def get_page_count(pdf_bytes: bytes) -> int:
    pdf = pdfium.PdfDocument(pdf_bytes)
    count = len(pdf)
    pdf.close()
    return count


def merge_pdfs(ordered_files) -> bytes:
    """ordered_files: list of (name, bytes) in desired output order."""
    writer = PdfWriter()
    for name, data in ordered_files:
        reader = PdfReader(io.BytesIO(data))
        for page in reader.pages:
            writer.add_page(page)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def split_pdf(pdf_bytes: bytes, split_after_pages: set) -> list:
    """
    split_after_pages: set of 1-indexed page numbers AFTER which a split occurs.
    Returns list of (filename_suffix, bytes) tuples for each resulting chunk.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)

    boundaries = sorted(split_after_pages)
    chunks = []
    start = 0
    for boundary in boundaries:
        chunks.append((start, boundary))  # 0-indexed [start, boundary)
        start = boundary
    chunks.append((start, total_pages))

    results = []
    for i, (start_idx, end_idx) in enumerate(chunks, start=1):
        writer = PdfWriter()
        for p in range(start_idx, end_idx):
            writer.add_page(reader.pages[p])
        buf = io.BytesIO()
        writer.write(buf)
        label = f"part_{i}_pages_{start_idx + 1}-{end_idx}"
        results.append((label, buf.getvalue()))
    return results


def ensure_folder(path_str: str) -> Path:
    path = Path(path_str).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_to_folder(folder: Path, filename: str, data: bytes) -> Path:
    filepath = folder / filename
    with open(filepath, "wb") as f:
        f.write(data)
    return filepath


# ----------------------------- UI: Home -----------------------------

def render_home():
    st.title("📄 PDF Utility")
    st.write("Choose what you'd like to do:")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✂️ Split PDF", use_container_width=True):
            st.session_state.mode = "split"
            st.rerun()
    with col2:
        if st.button("🔗 Merge PDFs", use_container_width=True):
            st.session_state.mode = "merge"
            st.rerun()


# ----------------------------- UI: Merge -----------------------------

def render_merge():
    st.title("🔗 Merge PDFs")
    if st.button("⬅ Back to home"):
        reset_and_go_home()
        return

    uploaded = st.file_uploader(
        "Upload PDF files to merge", type=["pdf"], accept_multiple_files=True, key="merge_uploader"
    )

    if not uploaded:
        st.info("Upload two or more PDF files to begin.")
        return

    if len(uploaded) < 2:
        st.warning("Please upload at least two PDF files to merge.")
        return

    # Build unique labels (index-prefixed so duplicate filenames don't collide),
    # cache raw bytes keyed by label.
    file_map = {}
    labels = []
    for i, f in enumerate(uploaded):
        label = f"{i + 1}. {f.name}"
        file_map[label] = f.getvalue()
        labels.append(label)

    st.subheader("Arrange merge order (drag and drop)")

    if SORTABLES_AVAILABLE:
        ordered_labels = sort_items(labels)
    else:
        st.warning(
            "Drag-and-drop component not installed. Falling back to manual ordering. "
            "Install `streamlit-sortables` for drag-and-drop (see README)."
        )
        ordered_labels = st.multiselect(
            "Click files in the order you'd like them merged:",
            options=labels,
            default=labels,
        )

    st.write("**Current order:**")
    for idx, label in enumerate(ordered_labels, start=1):
        st.write(f"{idx}. {label.split('. ', 1)[-1]}")

    st.subheader("Output settings")
    default_folder = str(Path.home() / "Downloads")
    output_folder = st.text_input("Output folder (server-side path)", value=default_folder)
    output_filename = st.text_input("Output file name", value="merged.pdf")

    if st.button("✅ Finish - Merge PDFs", type="primary"):
        if len(ordered_labels) != len(labels):
            st.error("Please include all uploaded files in the order list.")
            return
        try:
            ordered_files = [(label, file_map[label]) for label in ordered_labels]
            merged_bytes = merge_pdfs(ordered_files)

            filename = output_filename if output_filename.endswith(".pdf") else output_filename + ".pdf"

            try:
                folder = ensure_folder(output_folder)
                saved_path = save_to_folder(folder, filename, merged_bytes)
                st.success(f"Merged PDF saved to: {saved_path}")
            except Exception as e:
                st.warning(f"Could not write to folder on server ({e}). Use the download button below instead.")

            st.download_button(
                "⬇ Download merged PDF",
                data=merged_bytes,
                file_name=filename,
                mime="application/pdf",
            )
        except Exception as e:
            st.error(f"Failed to merge PDFs: {e}")


# ----------------------------- UI: Split -----------------------------

def render_split():
    st.title("✂️ Split PDF")
    if st.button("⬅ Back to home"):
        reset_and_go_home()
        return

    uploaded = st.file_uploader(
        "Upload a PDF to split", type=["pdf"], accept_multiple_files=False, key="split_uploader"
    )

    if not uploaded:
        st.info("Upload a PDF file to begin.")
        return

    pdf_bytes = uploaded.getvalue()

    try:
        total_pages = get_page_count(pdf_bytes)
    except Exception as e:
        st.error(f"Could not read PDF: {e}")
        return

    st.subheader(f"Pages ({total_pages} total) - mark where to split")
    st.caption("Check the box under a page to insert a split point right after that page.")

    if "split_points" not in st.session_state:
        st.session_state.split_points = set()

    cols_per_row = 4
    for row_start in range(0, total_pages, cols_per_row):
        cols = st.columns(cols_per_row)
        for col_offset, page_num in enumerate(range(row_start, min(row_start + cols_per_row, total_pages))):
            with cols[col_offset]:
                thumb = render_page_thumbnail(pdf_bytes, page_num)
                st.image(thumb, caption=f"Page {page_num + 1}", use_container_width=True)
                if page_num + 1 < total_pages:  # can't split after the last page
                    checked = (page_num + 1) in st.session_state.split_points
                    new_checked = st.checkbox(
                        f"Split after page {page_num + 1}",
                        value=checked,
                        key=f"split_after_{page_num + 1}",
                    )
                    if new_checked:
                        st.session_state.split_points.add(page_num + 1)
                    else:
                        st.session_state.split_points.discard(page_num + 1)

    st.subheader("Split summary")
    boundaries = sorted(st.session_state.split_points)
    if boundaries:
        ranges = []
        start = 1
        for b in boundaries:
            ranges.append(f"{start}-{b}")
            start = b + 1
        ranges.append(f"{start}-{total_pages}")
        st.write("Resulting files will contain pages: " + ", ".join(ranges))
    else:
        st.write("No split points selected - the whole document will be saved as one file.")

    st.subheader("Output settings")
    default_folder = str(Path.home() / "Downloads")
    output_folder = st.text_input("Output folder (server-side path)", value=default_folder)
    output_prefix = st.text_input("Output file name prefix", value=Path(uploaded.name).stem)

    if st.button("✅ Finish - Split PDF", type="primary"):
        try:
            results = split_pdf(pdf_bytes, st.session_state.split_points)

            saved_paths = []
            folder = None
            try:
                folder = ensure_folder(output_folder)
            except Exception as e:
                st.warning(f"Could not access folder on server ({e}). Use the download buttons below instead.")

            for label, data in results:
                filename = f"{output_prefix}_{label}.pdf"
                if folder is not None:
                    try:
                        path = save_to_folder(folder, filename, data)
                        saved_paths.append(path)
                    except Exception as e:
                        st.warning(f"Could not save {filename}: {e}")
                st.download_button(
                    f"⬇ Download {filename}",
                    data=data,
                    file_name=filename,
                    mime="application/pdf",
                    key=f"download_{filename}",
                )

            if saved_paths:
                st.success("Saved files:\n" + "\n".join(str(p) for p in saved_paths))
        except Exception as e:
            st.error(f"Failed to split PDF: {e}")


# ----------------------------- App entry -----------------------------

def reset_and_go_home():
    st.session_state.mode = "home"
    st.session_state.pop("split_points", None)
    st.rerun()


def main():
    if "mode" not in st.session_state:
        st.session_state.mode = "home"

    mode = st.session_state.mode
    if mode == "home":
        render_home()
    elif mode == "merge":
        render_merge()
    elif mode == "split":
        render_split()


if __name__ == "__main__":
    main()
