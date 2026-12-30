with open("app/ui/pages/batch_results.py", "r") as f:
    content = f.read()

content = content.replace(
    'filtered_data.sort(key=lambda x: x["score_val"], reverse=True)',
    'filtered_data.sort(key=lambda x: float(x["score_val"]) if x["score_val"] is not None else 0.0, reverse=True)'
)

content = content.replace(
    'escape_html(row[\'Candidate\'])',
    'escape_html(str(row[\'Candidate\']))'
)
content = content.replace(
    'escape_html(row[\'Filename\'])',
    'escape_html(str(row[\'Filename\']))'
)

selectbox_orig = """selected_cand = st.selectbox("Select Candidate for Deep Analysis", options=[d["candidate_id"] for d in filtered_data], format_func=lambda x: next((d["Candidate"] for d in table_data if d["candidate_id"] == x), x))"""

selectbox_new = """cand_options = [str(d["candidate_id"]) for d in filtered_data]
            def format_cand(x: str) -> str:
                for d in table_data:
                    if str(d["candidate_id"]) == x:
                        return str(d["Candidate"])
                return x
            selected_cand = st.selectbox("Select Candidate for Deep Analysis", options=cand_options, format_func=format_cand)"""

content = content.replace(selectbox_orig, selectbox_new)

with open("app/ui/pages/batch_results.py", "w") as f:
    f.write(content)
