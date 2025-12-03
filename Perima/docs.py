import streamlit as st
from docxtpl import DocxTemplate
import io
import re
import os

# --- 1. ROBUST PARSER ENGINE ---
def parse_raw_text(text):
    data = {}

    # Helper: Find values like "CLASS: VIII"
    def get_val(pattern, default=""):
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if match.strip():
                return match.strip()
        return default

    # Helper: Extract blocks of text but SKIP the Table of Contents
    def get_block(start_marker, end_markers):
        escaped_start = re.escape(start_marker)
        
        # 1. FIND THE CORRECT HEADER
        valid_start_idx = -1
        
        # We loop through EVERY time the word appears (e.g., "KEY CONCEPT")
        for match in re.finditer(escaped_start, text, re.IGNORECASE):
            start = match.start()
            
            # Check the 10 characters BEFORE the match
            prefix = text[max(0, start-10):start]
            
            # If the prefix ends with a number and dot (e.g., "1. " or "2."), it is the Index. SKIP IT.
            if re.search(r'\d+\.\s*$', prefix):
                continue
            
            # If no number found, we found the REAL header!
            valid_start_idx = match.end()
            break
            
        if valid_start_idx == -1:
            return ""

        # 2. FIND THE END MARKER
        remaining_text = text[valid_start_idx:]
        end_pattern = "|".join(map(re.escape, end_markers))
        
        end_match = re.search(end_pattern, remaining_text, re.IGNORECASE)
        
        if end_match:
            raw_content = remaining_text[:end_match.start()]
        else:
            raw_content = remaining_text

        # 3. CLEAN UP FORMATTING
        content = raw_content.strip()
        # Remove leading colons if they exist (e.g. "OBJECTIVE: To enable...")
        if content.startswith(":"):
            content = content[1:].strip()
            
        # Clean bullets
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        return '\n'.join(lines)

    # --- A. Header Info ---
    data['topic'] = get_val(r'TOPIC:\s*(.*)')
    data['class_std'] = get_val(r'CLASS:\s*(.*)')
    data['periods'] = get_val(r'NUMBER OF PERIODS:\s*(.*)')
    data['subject'] = get_val(r'SUBJECT:\s*(.*)')
    data['teacher_name'] = get_val(r'TEACHER:\s*(.*)')
    data['date_from'] = "DD-MM-YYYY"
    data['date_to'] = "DD-MM-YYYY"

    # --- B. Content Blocks ---
    data['key_concepts'] = get_block("KEY CONCEPT", ["CONTENT OUTLINE", "OBJECTIVE"])
    data['content_outline'] = get_block("CONTENT OUTLINE AND TEACHING POINTS", ["OBJECTIVE", "WHY WE TEACH"])
    data['objectives'] = get_block("OBJECTIVE", ["LEARNING OUTCOME"])
    data['learning_outcomes'] = get_block("LEARNING OUTCOME", ["HOW WE TEACH", "SET INDUCTION"])
    data['reflection'] = get_block("REFLECTION", ["EVALUATION AND REVIEW"])
    data['evaluation'] = get_block("EVALUATION AND REVIEW", ["Teacher Name", "GUIDE"])

    # --- C. Methodology ---
    how_we_teach_block = get_block("HOW WE TEACH", ["REFLECTION"])
    
    def get_method_line(key_num, text_block):
        # Finds "1. SET INDUCTION - Story..." or similar
        match = re.search(rf"{key_num}\.\s*.*?[–-]\s*(.*)", text_block, re.IGNORECASE)
        if match: return match.group(1).strip()
        
        # Backup: Grab line if no dash exists
        match_lazy = re.search(rf"{key_num}\.\s*[A-Z ]+\s+(.*)", text_block, re.IGNORECASE)
        return match_lazy.group(1).strip() if match_lazy else ""

    data['set_induction'] = get_method_line("1", how_we_teach_block)
    data['teaching_strategies'] = get_method_line("2", how_we_teach_block)
    data['group_activities'] = get_method_line("3", how_we_teach_block)
    data['lab_activity'] = get_method_line("4", how_we_teach_block)
    data['smart_class'] = get_method_line("5", how_we_teach_block)
    data['teaching_aids'] = get_method_line("6", how_we_teach_block)

    # --- D. Web Chart Bubbles ---
    concepts = [line for line in data['key_concepts'].split('\n') if len(line) > 3]
    concepts = [c.lstrip('•-–* ').strip() for c in concepts]
    
    data['web_chart_1'] = concepts[0] if len(concepts) > 0 else ""
    data['web_chart_2'] = concepts[1] if len(concepts) > 1 else ""
    data['web_chart_3'] = concepts[2] if len(concepts) > 2 else ""
    data['web_chart_4'] = concepts[3] if len(concepts) > 3 else ""

    return data

# --- 2. STREAMLIT UI ---
st.set_page_config(page_title="Lesson Plan Tool", layout="wide")
st.title("📄 Smart Lesson Plan Generator")

col1, col2 = st.columns([2, 1])

with col1:
    raw_input = st.text_area("Paste your Lesson Plan Text Here:", height=500)
    generate_btn = st.button("Generate Word Doc", type="primary")

with col2:
    st.info("Instructions")
    st.markdown("""
    1. Paste the raw text from your source.
    2. Click **Generate**.
    3. The tool automatically separates the 'Table of Contents' from the real 'Content'.
    """)

if generate_btn and raw_input:
    # Auto-detect template location
    base_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(base_dir, "ACD02-LP.docx")
    
    if not os.path.exists(template_path):
        st.error(f"⚠️ Template '{template_path}' not found! Please place 'ACD02-LP.docx' in the same folder.")
    else:
        try:
            # Parse
            context = parse_raw_text(raw_input)
            
            # Render
            doc = DocxTemplate(template_path)
            doc.render(context)
            
            # Save to RAM
            bio = io.BytesIO()
            doc.save(bio)
            
            st.success(f"✅ Success! Generated Plan for: {context['topic']}")
            
            # Download Button
            st.download_button(
                label="📥 Download .docx File",
                data=bio.getvalue(),
                file_name=f"LP_{context['class_std']}_{context['subject']}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
            
            # Debug view
            with st.expander("See Extracted Content (Debug)"):
                st.write(context)

        except Exception as e:
            st.error(f"Error: {e}")