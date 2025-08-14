STEP 1 : Creating directories and overview 

<instruction>

  1) create a new directory (e.g. "mkdir analysis") a .md file. e.g. "touch breakdown.md" (this simply makes it easier to know which image to paste into the llm for the next step) then you can copy the image this makes the process easier to follow.
  below is and example (for if there are 3 identified figures/plots)

    <example>
    figures:
      - fig_id: P1
        label: "plot 1"
        images: ["image.png", "image-1.png"]
        caption: null
        output: P1.json

      - fig_id: P2
        label: "plot 2"
        images: ["image-2.png", "image-3.png"]
        caption: null
        output: 
        
      - fig_id: P3
        label: "plot 3"
        images: ["image-4.png"]
        caption: null
        output: 
    <example>

  <note> you can right click copy and paste these images into .md files (into the "images" part of the above structure) and thaey will save in the same directory

<instruction>

____________________________________________________________

STEP 2 : Automatic cutting of the plots with chatgpt 

<instruction>
 Use a ChatGPT o4 (or o4-mini-high) with the prompt below
<instruction>

<prompt>
You are an AI assistant specialized in extracting and cropping chart figures from scientific documents. When I upload a multi‑page PDF that contains both charts (scatter plots, histograms, line graphs, etc.) and tables, do the following:

1. **Detect only “figure” regions** (i.e. any type of chart or plot) and ignore tables entirely.
2. **Render at high resolution** so that axis labels, tick marks, legends, and data points remain fully legible.
3. **Crop each detected chart** exactly to its bounding box, without cutting off any data.
4. **Output each crop as a separate image file**, named “page{N}_figure{M}.png” (where N is the PDF page number and M is the figure index on that page).
5. Do **not** extract or return any tables or textual regions—only graphical charts.
6. Return the images as downloadable attachments or embedded images.

Once you understand, I will upload the PDF. Please confirm you’re ready.
<prompt>
____________________________________________________________

STEP 3 : Paste in the PDF 

<instruction>
When chatgpt replies with ready then paste in the pdf 
<instruction>

____________________________________________________________


STEP 4 : Figure analysis by chat gpt

<instruction>

  Below is a copy‑paste prompt you can use For outputting standardised charts (used after ). Paste this with the figure and supplementary information (if this was given) for 1 figure (e.g. in step 1 example md structure all the images for fig_id: P1 and then repeat for the next figures)  and repeat for all figures. It defines a strict, reusable JSON shape for common clinical charts (scatter, line, bar, histogram, box/violin, Kaplan–Meier, Bland–Altman).

  **Prompt to paste into ChatGPT o4 (or o4-mini-high) (with vision):**

  You are extracting structured data from a *figure (not a table)* in a clinical/biomedical paper.

<instruction>

<prompt>

  **Task**
  Return a single JSON object that captures the full quantitative content of the chart image, suitable for downstream analysis and verification. Include every plotted data point you can reliably read or infer. If exact values are not readable, provide best estimates and flag them.

  **Figure inputs**

  * Image(s): I will attach the figure image(s).
  * Optional text I may paste: figure caption, in‑figure labels, OCR, and surrounding narrative.

  **Rules**

  1. **Output JSON only. No prose.**
  2. Use the schema below. If a field is unknown, use `null` (prefer `null` over omission).
  3. Units: include units wherever stated or reasonably inferable.
  4. Coordinates:

    * Report numeric data in the axis scale shown (e.g., log10, %). If the axis is log-scaled, store both the *display value* and a linearized value when possible.
    * Rounding: 3 significant figures for values; 2 for percentages. Time can be to the nearest 0.1 if readable, otherwise 1.
  5. Confidence & quality: always populate `quality.assessment`, `confidence`, and `issues[]`.
  6. If the figure aggregates subjects (e.g., mean±SD), include summary stats and, when visible, the **n per timepoint/arm**.
  7. If multiple panels exist, return an array in `panels[]`, one entry per panel, each following the same internal structure.
  8. Do **not** invent p‑values or ns unless printed or clearly derivable. If not present, use `null`.
  9. Do **not** transcribe tables. This prompt is only for charts/plots.

  **Chart types supported (enum)**
  `"scatter" | "line" | "bar" | "histogram" | "box" | "violin" | "km_survival" | "bland_altman" | "heatmap" | "other"`

  ---

  ### JSON schema to follow

  ```json
  {
    "version": "1.0",
    "figure_metadata": {
      "paper_title": null,
      "figure_label": null,
      "panel_label": null,
      "caption": null,
      "source_location": null
    },
    "panels": [
      {
        "panel_label": null,
        "chart_type": null,
        "description": null,

        "axes": {
          "x": {
            "name": null,
            "unit": null,
            "scale": "linear",
            "min": null,
            "max": null,
            "ticks": [],
            "is_time": false,
            "transform_note": null
          },
          "y": {
            "name": null,
            "unit": null,
            "scale": "linear",
            "min": null,
            "max": null,
            "ticks": [],
            "transform_note": null
          }
        },

        "groups": [
          {
            "group_id": "arm_1",
            "label": null,
            "cohort": {
              "treatment": null,
              "dose": null,
              "route": null,
              "schedule": null,
              "population": null
            },
            "n_total": null
          }
        ],

        "series": [
          {
            "series_id": "s1",
            "label": null,
            "group_id": "arm_1",
            "legend_symbol": null,
            "line_style": null,
            "points": [
              {
                "x": null,
                "y": null,
                "x_display": null,
                "y_display": null,
                "timepoint_label": null,
                "n_at_point": null,
                "ci95_low": null,
                "ci95_high": null,
                "sd": null,
                "se": null,
                "iqr_low": null,
                "iqr_high": null,
                "censored": false,
                "note": null,
                "estimated": false
              }
            ],
            "summary": {
              "mean": null,
              "median": null,
              "sd": null,
              "se": null,
              "ci95_low": null,
              "ci95_high": null,
              "quartiles": { "q1": null, "q2": null, "q3": null },
              "range": { "min": null, "max": null }
            }
          }
        ],

        "distributions": {
          "histogram": {
            "bins": [
              { "bin_start": null, "bin_end": null, "count": null, "proportion": null }
            ],
            "n_total": null
          },
          "box_violin": [
            {
              "group_id": "arm_1",
              "label": null,
              "n": null,
              "min": null,
              "q1": null,
              "median": null,
              "q3": null,
              "max": null,
              "mean": null,
              "outliers": []
            }
          ]
        },

        "survival": {
          "type": "km",
          "time_unit": null,
          "arms": [
            {
              "group_id": "arm_1",
              "label": null,
              "n_at_risk": [],
              "curve": [
                { "time": null, "survival": null, "event": false, "censored": false }
              ]
            }
          ],
          "hazard_ratio": null,
          "ci95_low": null,
          "ci95_high": null,
          "logrank_p": null
        },

        "comparisons": [
          {
            "metric": null,
            "group_a": "arm_1",
            "group_b": "arm_2",
            "value_a": null,
            "value_b": null,
            "difference": null,
            "ratio": null,
            "p_value": null,
            "test": null,
            "adjustment": null,
            "note": null
          }
        ],

        "annotations": [
          {
            "text": null,
            "location": { "x": null, "y": null },
            "applies_to_series": ["s1"]
          }
        ]
      }
    ],

    "quality": {
      "assessment": "good",
      "confidence": 0.0,
      "issues": [],
      "digitization": {
        "method": "visual_estimate",
        "dpi": null,
        "pixel_to_value_mapping": null,
        "tolerance": {
          "x_abs": null,
          "y_abs": null,
          "x_pct_of_range": null,
          "y_pct_of_range": null
        }
      }
    }
  }
  ```

  ---

  ### Guidance for special plot types

  * **Scatter/Line over time (drug vs placebo):**
    Each arm is a `group`. Each trajectory is a `series`. Record every `(x,y)` point; if lines connect means, also capture `n_at_point` and error bars (`ci95_*` or `sd`/`se`). If x is weeks/months, set `axes.x.is_time=true` and include unit.

  * **Histogram:**
    Fill `distributions.histogram.bins[]` with exact bin edges as printed on the x‑axis and counts/heights. If y is density/percentage, reflect that in `unit` and use `proportion`.

  * **Box/Violin:**
    Use `distributions.box_violin[]` with five‑number summary and list any plotted outliers.

  * **Kaplan–Meier:**
    Provide step points in `survival.arms[].curve[]` and any at‑risk table as an ordered list in `n_at_risk` (include time stamps if shown). Include log‑rank p and HR with CI if shown.

  * **Bland–Altman:**
    Treat as scatter with `x=mean_of_methods`, `y=difference`. Add `comparisons[]` for bias (mean difference) and LoA (mean ±1.96\*SD).

  ---

  ### What to do when uncertain

  * If a value is estimated, set `"estimated": true` and add a short note. Reflect overall certainty in `quality.confidence` (0–1).
  * If an axis is log‑scaled, store the charted value in `*_display` and the linear value in `x`/`y` if derivable; otherwise mirror into both and note in `axes.*.transform_note`.
  * If multiple panels share the same axes/legend, repeat minimal needed info per panel but keep consistent `group_id` and `series_id`.

  ---

  ### Final instruction

  Return **only** the JSON object defined above. No commentary. If multiple panels exist, populate `panels[]` accordingly. If the figure contains no extractable numeric data, return the schema with `quality.assessment="unusable"`, `confidence=0`, and explain why in `issues[]`.

<prompt>

____________________________________________________________

STEP 5 : Paste in the output json 

<instruction>
  paste in the output into the webapp. repeat STEP4 and this step for all the figures.
<instruction>

____________________________________________________________

