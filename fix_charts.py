with open("app/ui/components/charts.py", "r") as f:
    content = f.read()

content = content.replace("import plotly.express as px", "import plotly.express as px  # type: ignore")
content = content.replace("import plotly.graph_objects as go", "import plotly.graph_objects as go  # type: ignore")
content = content.replace("def plot_score_distribution(scores: list[float]):", "def plot_score_distribution(scores: list[float]) -> Any:")
content = content.replace("def plot_eligibility_funnel(analyzed: int, processed: int, eligible: int):", "def plot_eligibility_funnel(analyzed: int, processed: int, eligible: int) -> Any:")
content = content.replace("def plot_dimension_radar(dimensions: dict[str, float]):", "def plot_dimension_radar(dimensions: dict[str, float]) -> Any:")
content = content.replace("def plot_skill_coverage_bar(matched: int, partial: int, missing: int):", "def plot_skill_coverage_bar(matched: int, partial: int, missing: int) -> Any:")

with open("app/ui/components/charts.py", "w") as f:
    f.write(content)
