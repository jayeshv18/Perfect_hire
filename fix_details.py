import re
with open("app/ui/pages/candidate_details.py", "r") as f:
    content = f.read()

# 1. Imports
content = content.replace("from app.database.repositories import (", "from app.database.repositories import (\n    JobRepository,")
content = content.replace("plot_dimension_radar, plot_skill_coverage_bar", "plot_dimension_radar, plot_skill_coverage_bar, plot_dimension_bar")

# 2. Fetch Job and req_map
db_query_block = """    resume = db.query(ResumeDocument).filter(ResumeDocument.candidate_id == candidate_id, ResumeDocument.batch_id == batch_id).first()"""
new_db_query_block = """    job_repo = JobRepository(db)
    job = job_repo.get_job_by_batch(batch_id)
    req_map = {str(r.requirement_id): str(r.name) for r in job.requirements} if job else {}
    
    resume = db.query(ResumeDocument).filter(ResumeDocument.candidate_id == candidate_id, ResumeDocument.batch_id == batch_id).first()"""
content = content.replace(db_query_block, new_db_query_block)

# 3. Unique Requirement Counts
old_counts = """        exact = sum(1 for m in matches if m.match_type.upper() == 'EXACT')
        partial = sum(1 for m in matches if m.match_type.upper() in ('PARTIAL', 'SEMANTIC', 'ADJACENT'))
        missing = sum(1 for m in matches if m.match_type.upper() == 'MISSING')"""
new_counts = """        exact_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'EXACT'}
        partial_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() in ('PARTIAL', 'SEMANTIC', 'ADJACENT')} - exact_reqs
        missing_reqs = {str(m.requirement_id) for m in matches if m.match_type.upper() == 'MISSING'} - exact_reqs - partial_reqs
        
        exact = len(exact_reqs)
        partial = len(partial_reqs)
        missing = len(missing_reqs)"""
content = content.replace(old_counts, new_counts)

# 4. Eligibility Formatting
old_elig_blocks = """                        st.markdown(f"<div style='font-size: 14px; color: #171717; font-weight: 600;'>Blocking Requirements Missing:</div><ul style='font-size: 14px;'>{html_blocks}</ul>", unsafe_allow_html=True)
                    else:
                        st.markdown("<div style='font-size: 14px; color: #171717;'>Score below threshold.</div>", unsafe_allow_html=True)"""
new_elig_blocks = """                        html_blocks = ", ".join([escape_html(str(b)) for b in blocks])
                        st.markdown(f"<div style='font-size: 14px; color: #171717; font-weight: 600;'>Reason</div><div style='font-size: 14px; color: #737373;'>Blocking requirement<br>{html_blocks}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='font-size: 14px; color: #171717; font-weight: 600;'>Reason</div><div style='font-size: 14px; color: #737373;'>Score below threshold ({int(settings.eligibility_threshold)} required)</div>", unsafe_allow_html=True)"""
content = content.replace(old_elig_blocks, new_elig_blocks)

# 5. Score Visualization
old_radar = """            if dim_valid:
                r_fig = plot_dimension_radar(dim_valid)
                if r_fig:
                    st.plotly_chart(r_fig, use_container_width=True, config={'displayModeBar': False})"""
new_radar = """            if dim_valid:
                if len(dim_valid) <= 2:
                    r_fig = plot_dimension_bar(dim_valid)
                else:
                    r_fig = plot_dimension_radar(dim_valid)
                if r_fig:
                    st.plotly_chart(r_fig, use_container_width=True, config={'displayModeBar': False})
            else:
                st.info("No applicable dimensions scored.")"""
content = content.replace(old_radar, new_radar)

# 6. Match Analysis Table req_name mapping
old_req_name = """        fallback = str(m.match_id)[:8]
        req_name = getattr(m, "requirement_name", fallback)
        if not req_name:
            req_name = fallback"""
new_req_name = """        fallback = str(m.requirement_id)[:8]
        req_name = req_map.get(str(m.requirement_id), fallback)"""
content = content.replace(old_req_name, new_req_name)

# 7. Evidence Graph req_map
old_ev = """    render_evidence_relationships(sorted_matches, result)"""
new_ev = """    render_evidence_relationships(sorted_matches, result, req_map)"""
content = content.replace(old_ev, new_ev)

# 8. Skill Gap naming
old_gap = """str(counterfactual.highest_impact_skill)"""
new_gap = """req_map.get(str(counterfactual.highest_impact_skill), str(counterfactual.highest_impact_skill))"""
content = content.replace(old_gap, new_gap)

with open("app/ui/pages/candidate_details.py", "w") as f:
    f.write(content)
