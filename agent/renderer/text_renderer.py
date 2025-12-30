from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import (
    MSO_AUTO_SIZE,
    MSO_VERTICAL_ANCHOR,
    PP_ALIGN
)


def parse_markdown(text: str):
    """
    Very lightweight Markdown parser.
    Supports:
    - # Heading
    - - Bullet
    - **bold**
    - *italic*
    - | Table |
    """

    lines = []
    in_table = False
    table_rows = []

    for raw in text.split("\n"):
        line = raw.strip()

        # Check if this is a table row (contains | separators)
        if "|" in line and len(line.split("|")) >= 3:
            # This looks like a table row
            if not in_table:
                in_table = True
                table_rows = []

            # Parse table row
            cells = [cell.strip() for cell in line.split("|") if cell.strip()]
            table_rows.append(cells)
        else:
            # Not a table row - end table if we were in one
            if in_table:
                if table_rows:
                    lines.append({
                        "type": "table",
                        "rows": table_rows
                    })
                in_table = False
                table_rows = []

            # Handle regular markdown
            if line.startswith("# "):
                lines.append({
                    "type": "heading",
                    "text": line[2:]
                })

            elif line.startswith("- "):
                lines.append({
                    "type": "bullet",
                    "text": line[2:]
                })

            else:
                lines.append({
                    "type": "paragraph",
                    "text": line
                })

    # Handle table at end of text
    if in_table and table_rows:
        lines.append({
            "type": "table",
            "rows": table_rows
        })

    return lines


def apply_inline_formatting(run, text):
    """
    Applies **bold** and *italic* inline formatting.
    Note: Base text_style properties should be set at paragraph level.
    """
    bold = False
    italic = False

    while text:
        if text.startswith("**"):
            bold = not bold
            text = text[2:]
        elif text.startswith("*"):
            italic = not italic
            text = text[1:]
        else:
            char = text[0]
            run.text += char
            run.font.bold = bold
            run.font.italic = italic
            text = text[1:]


def render_table(slide, el, table_data):
    """Render a markdown table as a PowerPoint table."""
    rows = table_data["rows"]
    if len(rows) < 2:  # Need at least header + separator
        return

    # Skip the separator row and count actual data rows
    data_rows = [row for row_idx, row in enumerate(rows) if row_idx != 1]  # Skip separator row
    num_rows = len(data_rows)
    num_cols = len(rows[0]) if rows else 0

    if num_rows == 0 or num_cols == 0:
        return

    left = Inches(el.position.x)
    top = Inches(el.position.y)
    width = Inches(el.size.width)
    height = Inches(el.size.height)

    # Create table
    table_shape = slide.shapes.add_table(num_rows, num_cols, left, top, width, height)
    table = table_shape.table

    # Fill table data
    for row_idx, row_data in enumerate(data_rows):
        for col_idx, cell_text in enumerate(row_data):
            if col_idx < num_cols:
                cell = table.cell(row_idx, col_idx)

                # Clear existing text
                cell.text_frame.clear()

                # Create a paragraph for the cell
                p = cell.text_frame.add_paragraph()

                # Apply inline markdown formatting to the cell text
                run = p.add_run()
                apply_inline_formatting(run, cell_text)

                # Set font properties from text_style if available
                if hasattr(el, 'text_style') and el.text_style:
                    for run in p.runs:
                        run.font.size = Pt(el.text_style.font_size)
                        run.font.name = el.text_style.font_family
                        run.font.color.rgb = RGBColor.from_string(
                            el.text_style.color.replace("#", "")
                        )
                        if el.text_style.bold:
                            run.font.bold = True
                        if el.text_style.italic:
                            run.font.italic = True
                        if el.text_style.underline:
                            run.font.underline = True
                else:
                    # Fallback to old font properties
                    for run in p.runs:
                        run.font.size = Pt(el.font.size)
                        run.font.name = el.font.family
                        run.font.color.rgb = RGBColor.from_string(
                            el.font.color.replace("#", "")
                        )

                # Make first row (header) bold by default, but respect text_style
                if row_idx == 0 and (not hasattr(el, 'text_style') or not el.text_style or not el.text_style.bold):
                    for run in p.runs:
                        # Set bold for header row, but don't override if markdown or text_style already set it
                        if run.text.strip() and not run.font.bold:
                            run.font.bold = True


def render_text(slide, el, slide_data):
    """
    Renders text with:
    - Markdown support
    - Bullet points
    - Tables
    - Auto wrapping
    - Auto resizing
    """

    parsed_lines = parse_markdown(el.content)

    # Check if this is a bullet layout type slide
    is_bullet_layout = slide_data.layout_type == "bullet"

    # Check if content contains only a table
    has_table = any(item["type"] == "table" for item in parsed_lines)
    has_other_content = any(item["type"] != "table" for item in parsed_lines)

    if has_table and not has_other_content:
        # Content is only a table, render as table
        table_item = next(item for item in parsed_lines if item["type"] == "table")
        render_table(slide, el, table_item)
        return

    # Create textbox for regular text content
    left = Inches(el.position.x)
    top = Inches(el.position.y)
    width = Inches(el.size.width)
    height = Inches(el.size.height)

    # Debug: print position being used
    # print(f"[DEBUG] Creating textbox at ({el.position.x}, {el.position.y}) size ({el.size.width}, {el.size.height})")

    textbox = slide.shapes.add_textbox(left, top, width, height)

    # Explicitly set position and size (in case add_textbox doesn't respect them)
    textbox.left = left
    textbox.top = top
    textbox.width = width
    textbox.height = height

    # Verify position was set correctly
    # print(f"[DEBUG] Textbox created at ({textbox.left}, {textbox.top}) size ({textbox.width}, {textbox.height})")

    tf = textbox.text_frame
    tf.word_wrap = True
    # Disable auto_size to prevent text boxes from expanding and overlapping
    tf.auto_size = MSO_AUTO_SIZE.NONE

    # Apply text_style properties if available
    if hasattr(el, 'text_style') and el.text_style:
        # Vertical alignment
        if el.text_style.valign == "middle":
            tf.vertical_anchor = MSO_VERTICAL_ANCHOR.MIDDLE
        elif el.text_style.valign == "bottom":
            tf.vertical_anchor = MSO_VERTICAL_ANCHOR.BOTTOM
        else:
            tf.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP

        # Margins
        if el.text_style.margin:
            tf.margin_top = Inches(el.text_style.margin.top) if el.text_style.margin.unit == "inches" else Pt(el.text_style.margin.top)
            tf.margin_right = Inches(el.text_style.margin.right) if el.text_style.margin.unit == "inches" else Pt(el.text_style.margin.right)
            tf.margin_bottom = Inches(el.text_style.margin.bottom) if el.text_style.margin.unit == "inches" else Pt(el.text_style.margin.bottom)
            tf.margin_left = Inches(el.text_style.margin.left) if el.text_style.margin.unit == "inches" else Pt(el.text_style.margin.left)
        else:
            # Default margins
            tf.margin_bottom = Pt(6)
            tf.margin_top = Pt(6)
            tf.margin_left = Pt(6)
            tf.margin_right = Pt(6)
    else:
        tf.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
        # Add small margins to prevent text from touching edges
        tf.margin_bottom = Pt(6)
        tf.margin_top = Pt(6)
        tf.margin_left = Pt(6)
        tf.margin_right = Pt(6)

    tf.clear()

    # Ensure textbox doesn't move after content is added
    original_left = textbox.left
    original_top = textbox.top

    for item in parsed_lines:
        if item["type"] == "table":
            # For mixed content, render table as text (fallback)
            # This is a limitation - mixed content with tables not fully supported
            for row in item["rows"]:
                if row:  # Skip separator rows
                    row_text = " | ".join(cell.strip() for cell in row if cell.strip())
                    if row_text and not all(cell.strip() in ["---", ""] for cell in row):
                        p = tf.add_paragraph()
                        p.font.size = Pt(el.font.size)
                        run = p.add_run()
                        run.text = row_text
                        p.space_after = Pt(6)

        else:
            p = tf.add_paragraph()

            # ---------- BULLET FORMATTING ----------
            # Apply bullet formatting first, regardless of text_style
            is_bullet_item = el.role == "bullet" or item["type"] == "bullet" or (is_bullet_layout and item["type"] == "bullet")
            if is_bullet_item:
                # Set paragraph level for bullet formatting
                p.level = 1
                # Explicitly set bullet character via XML
                try:
                    from pptx.oxml import parse_xml
                    pPr = p._element.get_or_add_pPr()
                    # Create bullet character element
                    buChar_xml = '<a:buChar xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" char="•"/>'
                    buChar = parse_xml(buChar_xml)
                    pPr.append(buChar)
                except Exception as e:
                    # If bullet formatting fails, continue without it
                    pass

            # ---------- TEXT STYLE APPLICATION ----------
            # Use text_style if available, otherwise fall back to role-based logic
            if hasattr(el, 'text_style') and el.text_style:
                # Apply text_style properties
                p.font.size = Pt(el.text_style.font_size)
                p.font.name = el.text_style.font_family

                if el.text_style.bold:
                    p.font.bold = True
                if el.text_style.italic:
                    p.font.italic = True
                if el.text_style.underline:
                    p.font.underline = True

                p.font.color.rgb = RGBColor.from_string(
                    el.text_style.color.replace("#", "")
                )

                # Alignment
                if el.text_style.align == "center":
                    p.alignment = PP_ALIGN.CENTER
                elif el.text_style.align == "right":
                    p.alignment = PP_ALIGN.RIGHT
                else:
                    p.alignment = PP_ALIGN.LEFT

                # Line spacing
                if el.text_style.line_spacing:
                    p.line_spacing = el.text_style.line_spacing

            else:
                # ---------- FALLBACK ROLE-BASED LOGIC ----------
                if item["type"] == "heading":
                    p.font.size = Pt(el.font.size + 6)
                    p.font.bold = True
                    p.alignment = PP_ALIGN.CENTER

                else:
                    p.font.size = Pt(el.font.size)
                    p.alignment = PP_ALIGN.LEFT

                # Apply fallback font color for non-bullet items
                if not is_bullet_item:
                    p.font.name = el.font.family
                    p.font.color.rgb = RGBColor.from_string(
                        el.font.color.replace("#", "")
                    )

            # ---------- INLINE MARKDOWN ----------
            run = p.add_run()
            apply_inline_formatting(run, item["text"])

            p.space_after = Pt(6)

    # Ensure position hasn't changed after adding content
    if textbox.left != original_left or textbox.top != original_top:
        textbox.left = original_left
        textbox.top = original_top
