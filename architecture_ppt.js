/**
 * architecture_ppt.js
 * Generate Semantic Subtitle architecture summary PPT using pptxgenjs
 * Color scheme: Teal Trust
 * Fonts: Georgia (titles) + Calibri (body)
 */

const PptxGenJS = require("pptxgenjs");

// ========== Color Scheme ==========
const COLORS = {
  primary:   "028090",
  secondary: "00A896",
  accent:    "02C39A",
  text:      "1A1A2E",
  bg:        "F0F7FA",
  white:     "FFFFFF",
  darkBlue:  "0B1D3A",
  lightTeal: "E0F5F1",
  midGray:   "666666",
  tableBorder: "B0D4D0",
  tableHeaderBg: "028090",
  tableAltRow: "EAF7F5",
};

const FONTS = {
  title: "Georgia",
  body:  "Calibri",
};

// ========== Utility Functions ==========
function addSlideNumber(pptx, slide, num, total) {
  slide.addText(num + " / " + total, {
    x: 8.8, y: 7.0, w: 1.0, h: 0.3,
    fontSize: 9, fontFace: FONTS.body, color: COLORS.midGray,
    align: "right",
  });
}

function addFooterBar(slide, pptx) {
  slide.addShape(pptx.ShapeType.rect, {
    x: 0, y: 7.15, w: 10, h: 0.1,
    fill: { color: COLORS.accent },
  });
}

function addTitleBar(slide, pptx, title) {
  slide.addShape(pptx.ShapeType.rect, {
    x: 0, y: 0, w: 10, h: 1.0,
    fill: { color: COLORS.primary },
  });
  slide.addText(title, {
    x: 0.6, y: 0.15, w: 4, h: 0.7,
    fontSize: 28, fontFace: FONTS.title, color: COLORS.white, bold: true,
  });
}

// ========== Main ==========
async function main() {
  const pptx = new PptxGenJS();
  pptx.layout = "LAYOUT_WIDE";
  pptx.author = "Semantic Subtitle";
  pptx.title = "Semantic Subtitle - Architecture Summary";

  const TOTAL = 8;

  // ================================================================
  // Slide 1 - Cover
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.darkBlue };

    slide.addShape(pptx.ShapeType.rect, {
      x: 1.0, y: 2.3, w: 3.0, h: 0.06,
      fill: { color: COLORS.accent },
    });

    slide.addText("\u8BED\u4E49\u5B57\u5E55\u751F\u6210\u5668", {
      x: 1.0, y: 2.5, w: 8.0, h: 1.2,
      fontSize: 40, fontFace: FONTS.title, color: COLORS.white,
      bold: true,
    });

    slide.addText("Semantic Subtitle", {
      x: 1.0, y: 3.6, w: 8.0, h: 0.6,
      fontSize: 22, fontFace: FONTS.body, color: COLORS.accent,
    });

    slide.addShape(pptx.ShapeType.rect, {
      x: 1.0, y: 4.4, w: 3.0, h: 0.06,
      fill: { color: COLORS.accent },
    });

    slide.addText("\u57FA\u4E8E\u591A\u6A21\u6001\u878D\u5408\u7684\u667A\u80FD\u5B57\u5E55\u751F\u6210\u5DE5\u5177", {
      x: 1.0, y: 4.7, w: 8.0, h: 0.5,
      fontSize: 16, fontFace: FONTS.body, color: "A0B8C8",
    });

    slide.addText("v0.1.0", {
      x: 8.2, y: 6.5, w: 1.2, h: 0.3,
      fontSize: 10, fontFace: FONTS.body, color: "607080",
      align: "right",
    });
  }

  // ================================================================
  // Slide 2 - Table of Contents
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u76EE\u5F55");

    const tocItems = [
      { num: "01", label: "\u9879\u76EE\u6982\u8FF0" },
      { num: "02", label: "\u7CFB\u7EDF\u67B6\u6784" },
      { num: "03", label: "\u6838\u5FC3\u6A21\u5757" },
      { num: "04", label: "\u6570\u636E\u6D41" },
      { num: "05", label: "\u914D\u7F6E\u53C2\u6570" },
      { num: "06", label: "\u4F7F\u7528\u65B9\u5F0F" },
    ];

    tocItems.forEach(function(item, i) {
      const yBase = 1.5 + i * 0.85;
      slide.addShape(pptx.ShapeType.ellipse, {
        x: 1.2, y: yBase, w: 0.55, h: 0.55,
        fill: { color: COLORS.primary },
      });
      slide.addText(item.num, {
        x: 1.2, y: yBase, w: 0.55, h: 0.55,
        fontSize: 14, fontFace: FONTS.body, color: COLORS.white,
        bold: true, align: "center", valign: "middle",
      });
      slide.addText(item.label, {
        x: 2.1, y: yBase, w: 5, h: 0.55,
        fontSize: 20, fontFace: FONTS.body, color: COLORS.text,
        valign: "middle",
      });
      slide.addShape(pptx.ShapeType.rect, {
        x: 2.1, y: yBase + 0.52, w: 6.0, h: 0.02,
        fill: { color: COLORS.tableBorder },
      });
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 2, TOTAL);
  }

  // ================================================================
  // Slide 3 - Project Overview
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u9879\u76EE\u6982\u8FF0");

    const cards = [
      {
        title: "\u6838\u5FC3\u529F\u80FD",
        items: [
          "\u97F3\u9891\u8F6C\u5B57\u5E55\uFF08ASR\uFF09",
          "\u8BED\u4E49\u5206\u5272\uFF08\u591A\u6A21\u6001\u878D\u5408\uFF09",
          "\u53EF\u9009\u7FFB\u8BD1\uFF08LLM\uFF09"
        ],
      },
      {
        title: "\u6280\u672F\u7279\u70B9",
        items: [
          "\u591A\u6A21\u6001\u878D\u5408\uFF1A\u97F3\u9891\u505C\u987F + NLP + LLM",
          "500ms \u5BB9\u5DEE\u7A97\u53E3\u805A\u7C7B",
          "\u52A0\u6743\u7F6E\u4FE1\u5EA6\u878D\u5408\u7B56\u7565"
        ],
      },
      {
        title: "\u8F93\u51FA\u652F\u6301",
        items: [
          "SRT / VTT / TXT \u683C\u5F0F",
          "\u53CC\u8BED\u5B57\u5E55\uFF08\u4E2D\u82F1\u5BF9\u7167\uFF09",
          "\u81EA\u52A8\u65F6\u957F\u5BF9\u9F50"
        ],
      },
      {
        title: "\u6838\u5FC3\u4F9D\u8D56",
        items: [
          "FunASR Paraformer\uFF08\u8BED\u97F3\u8BC6\u522B\uFF09",
          "Ollama + Qwen\uFF08LLM\uFF09",
          "spaCy\uFF08NLP \u5206\u53E5\uFF09"
        ],
      },
    ];

    cards.forEach(function(card, i) {
      const col = i % 2;
      const row = Math.floor(i / 2);
      const xBase = 0.5 + col * 4.8;
      const yBase = 1.3 + row * 2.8;

      slide.addShape(pptx.ShapeType.roundRect, {
        x: xBase, y: yBase, w: 4.4, h: 2.5,
        rectRadius: 0.1,
        fill: { color: COLORS.white },
        shadow: { type: "outer", blur: 6, offset: 2, color: "000000", opacity: 0.1 },
      });

      slide.addShape(pptx.ShapeType.rect, {
        x: xBase, y: yBase, w: 4.4, h: 0.06,
        fill: { color: COLORS.accent },
      });

      slide.addText(card.title, {
        x: xBase + 0.3, y: yBase + 0.2, w: 3.8, h: 0.4,
        fontSize: 16, fontFace: FONTS.title, color: COLORS.primary, bold: true,
      });

      card.items.forEach(function(item, j) {
        slide.addText(item, {
          x: xBase + 0.5, y: yBase + 0.7 + j * 0.5, w: 3.6, h: 0.4,
          fontSize: 12, fontFace: FONTS.body, color: COLORS.text,
          bullet: { type: "bullet", color: COLORS.secondary },
        });
      });
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 3, TOTAL);
  }

  // ================================================================
  // Slide 4 - System Architecture Diagram
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u7CFB\u7EDF\u67B6\u6784");

    // Main flow (horizontal)
    const mainSteps = [
      { label: "\u97F3\u9891\u8F93\u5165", color: "3A7CA5" },
      { label: "ASR \u8BED\u97F3\u8BC6\u522B", color: COLORS.primary },
      { label: "\u591A\u6A21\u6001\u878D\u5408\u5206\u5272", color: "D35400" },
      { label: "\u7FFB\u8BD1(\u53EF\u9009)", color: "8E44AD" },
      { label: "\u5B57\u5E55\u5BFC\u51FA", color: "27AE60" },
    ];

    const boxW = 1.5, boxH = 0.7, gap = 0.35;
    const startX = (10 - (mainSteps.length * boxW + (mainSteps.length - 1) * gap)) / 2;
    const mainY = 1.6;

    mainSteps.forEach(function(step, i) {
      const x = startX + i * (boxW + gap);
      slide.addShape(pptx.ShapeType.roundRect, {
        x: x, y: mainY, w: boxW, h: boxH,
        rectRadius: 0.08,
        fill: { color: step.color },
        shadow: { type: "outer", blur: 4, offset: 2, color: "000000", opacity: 0.15 },
      });
      slide.addText(step.label, {
        x: x, y: mainY, w: boxW, h: boxH,
        fontSize: 12, fontFace: FONTS.body, color: COLORS.white,
        bold: true, align: "center", valign: "middle",
      });
      if (i < mainSteps.length - 1) {
        var arrowX = x + boxW + 0.02;
        slide.addText("\u25B6", {
          x: arrowX, y: mainY + 0.1, w: 0.3, h: 0.5,
          fontSize: 16, color: COLORS.midGray, align: "center", valign: "middle",
        });
      }
    });

    // Three sub-inputs (vertical)
    var fusionBoxX = startX + 2 * (boxW + gap);
    var fusionBoxCenterX = fusionBoxX + boxW / 2;

    var subSteps = [
      { label: "\u97F3\u9891\u505C\u987F\u68C0\u6D4B", color: "E67E22", file: "pause_detector.py" },
      { label: "NLP \u5206\u53E5", color: "2980B9", file: "nlp_splitter.py" },
      { label: "LLM \u8BED\u4E49\u5206\u5272", color: "8E44AD", file: "llm_splitter.py" },
    ];

    var subBoxW = 1.8, subBoxH = 0.65;
    var subStartY = 3.2;
    var subGap = 0.3;

    subSteps.forEach(function(step, i) {
      var y = subStartY + i * (subBoxH + subGap);
      var x = fusionBoxCenterX - subBoxW / 2;

      slide.addShape(pptx.ShapeType.roundRect, {
        x: x, y: y, w: subBoxW, h: subBoxH,
        rectRadius: 0.06,
        fill: { color: step.color },
        shadow: { type: "outer", blur: 3, offset: 1, color: "000000", opacity: 0.1 },
      });
      slide.addText(step.label, {
        x: x, y: y, w: subBoxW, h: subBoxH - 0.2,
        fontSize: 11, fontFace: FONTS.body, color: COLORS.white,
        bold: true, align: "center", valign: "middle",
      });
      slide.addText(step.file, {
        x: x, y: y + subBoxH - 0.22, w: subBoxW, h: 0.22,
        fontSize: 8, fontFace: FONTS.body, color: "FFFFFFAA",
        align: "center", valign: "middle",
      });
    });

    // Vertical connecting line
    slide.addShape(pptx.ShapeType.rect, {
      x: fusionBoxCenterX - 0.015, y: mainY + boxH, w: 0.03, h: subStartY - mainY - boxH + 0.05,
      fill: { color: COLORS.midGray },
    });

    // Up arrow
    slide.addText("\u25B2", {
      x: fusionBoxCenterX - 0.15, y: mainY + boxH + 0.05, w: 0.3, h: 0.35,
      fontSize: 14, color: COLORS.midGray, align: "center", valign: "middle",
    });

    // Bottom description
    slide.addShape(pptx.ShapeType.roundRect, {
      x: 0.8, y: 5.8, w: 8.4, h: 1.0,
      rectRadius: 0.08,
      fill: { color: COLORS.white },
      line: { color: COLORS.tableBorder, width: 1 },
    });
    slide.addText("\u878D\u5408\u7B56\u7565\uFF1A\u4E09\u79CD\u4FE1\u53F7\u901A\u8FC7 500ms \u5BB9\u5DEE\u7A97\u53E3\u805A\u7C7B\uFF0C\u52A0\u6743\u878D\u5408\uFF08\u505C\u987F 0.4 + NLP 0.3 + LLM 0.3\uFF09\uFF0C\u591A\u6765\u6E90\u652F\u6301\u7684\u5206\u5272\u70B9\u7F6E\u4FE1\u5EA6\u66F4\u9AD8\u3002", {
      x: 1.0, y: 5.9, w: 8.0, h: 0.8,
      fontSize: 11, fontFace: FONTS.body, color: COLORS.text,
      valign: "middle",
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 4, TOTAL);
  }

  // ================================================================
  // Slide 5 - Core Modules Table
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u6838\u5FC3\u6A21\u5757");

    var hdrOpts = { bold: true, color: COLORS.white, fill: { color: COLORS.tableHeaderBg }, fontFace: FONTS.title, fontSize: 11, align: "center", valign: "middle" };

    var headerRow = [
      { text: "\u6A21\u5757", options: hdrOpts },
      { text: "\u6587\u4EF6", options: hdrOpts },
      { text: "\u529F\u80FD", options: hdrOpts },
      { text: "\u8F93\u5165", options: hdrOpts },
      { text: "\u8F93\u51FA", options: hdrOpts },
    ];

    var dataRows = [
      ["ASR", "asr.py", "\u8BED\u97F3\u8BC6\u522B", "\u97F3\u9891\u6587\u4EF6", "TranscriptionResult"],
      ["\u505C\u987F\u68C0\u6D4B", "pause_detector.py", "\u68C0\u6D4B\u9759\u97F3\u6BB5", "\u97F3\u9891\u6587\u4EF6", "List[PausePoint]"],
      ["NLP \u5206\u5272", "nlp_splitter.py", "\u8BED\u6CD5\u5206\u53E5", "\u6587\u672C/\u8BCD\u5217\u8868", "\u53E5\u5B50\u5206\u7EC4"],
      ["LLM \u5206\u5272", "llm_splitter.py", "\u8BED\u4E49\u5206\u5272", "\u6587\u672C/\u8BCD\u5217\u8868", "\u53E5\u5B50\u5206\u7EC4"],
      ["\u878D\u5408", "fusion.py", "\u591A\u4FE1\u53F7\u878D\u5408", "\u6240\u6709\u4FE1\u53F7", "List[Segment]"],
      ["\u7FFB\u8BD1", "llm_splitter.py", "\u6279\u91CF\u7FFB\u8BD1", "List[Segment]", "\u5E26\u7FFB\u8BD1Segment"],
      ["\u5BFC\u51FA", "exporter.py", "\u683C\u5F0F\u5316\u8F93\u51FA", "List[Segment]", "SRT/VTT/TXT"],
    ];

    var tableRows = [headerRow];
    dataRows.forEach(function(row, i) {
      var bg = i % 2 === 0 ? { color: COLORS.white } : { color: COLORS.tableAltRow };
      tableRows.push(
        row.map(function(cell) {
          return {
            text: cell,
            options: { fontFace: FONTS.body, fontSize: 10, color: COLORS.text, fill: bg, valign: "middle", align: "center" },
          };
        })
      );
    });

    slide.addTable(tableRows, {
      x: 0.4, y: 1.3, w: 9.2,
      colW: [1.2, 2.0, 1.6, 2.0, 2.4],
      rowH: [0.45, 0.42, 0.42, 0.42, 0.42, 0.42, 0.42, 0.42],
      border: { type: "solid", pt: 0.5, color: COLORS.tableBorder },
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 5, TOTAL);
  }

  // ================================================================
  // Slide 6 - Data Flow Details
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u6570\u636E\u6D41\u8BE6\u89E3");

    var steps = [
      {
        title: "Step 1: ASR \u8BED\u97F3\u8BC6\u522B (FunASR Paraformer)",
        color: COLORS.primary,
        lines: [
          "\u8F93\u5165\uFF1A\u97F3\u9891\u6587\u4EF6 (mp3/wav/m4a)",
          "\u8F93\u51FA\uFF1ATranscriptionResult {segments, words, duration_ms}",
        ],
      },
      {
        title: "Step 2: \u591A\u6A21\u6001\u878D\u5408 (fusion.py)",
        color: "D35400",
        lines: [
          "\u5E76\u884C\u6536\u96C6\uFF1A\u505C\u987F\u68C0\u6D4B + NLP \u5206\u53E5 + LLM \u5206\u5272",
          "500ms \u5BB9\u5DEE\u7A97\u53E3\u805A\u7C7B\u878D\u5408",
          "\u540E\u5904\u7406\uFF1A\u5408\u5E76\u77ED\u7247\u6BB5 + \u62C6\u5206\u957F\u7247\u6BB5",
        ],
      },
      {
        title: "Step 3: \u7FFB\u8BD1 (\u53EF\u9009, LLMTranslator)",
        color: "8E44AD",
        lines: [
          "\u6BCF 20 \u6761\u4E00\u6279\uFF0C\u5E26\u4E0A\u4E0B\u6587\u6279\u91CF\u7FFB\u8BD1",
          "\u4F7F\u7528 Qwen \u6A21\u578B\uFF0C\u652F\u6301\u591A\u8BED\u8A00",
        ],
      },
      {
        title: "Step 4: \u5BFC\u51FA (exporter.py)",
        color: "27AE60",
        lines: [
          "\u65F6\u957F\u5BF9\u9F50 + \u53BB\u91CD\u53E0 + \u683C\u5F0F\u5316\u8F93\u51FA",
          "\u652F\u6301 SRT / VTT / TXT \u683C\u5F0F",
        ],
      },
    ];

    steps.forEach(function(step, i) {
      var yBase = 1.3 + i * 1.4;

      slide.addShape(pptx.ShapeType.roundRect, {
        x: 0.5, y: yBase, w: 0.5, h: 0.5,
        rectRadius: 0.06,
        fill: { color: step.color },
      });
      slide.addText(String(i + 1), {
        x: 0.5, y: yBase, w: 0.5, h: 0.5,
        fontSize: 18, fontFace: FONTS.title, color: COLORS.white,
        bold: true, align: "center", valign: "middle",
      });

      slide.addText(step.title, {
        x: 1.2, y: yBase, w: 8.0, h: 0.4,
        fontSize: 13, fontFace: FONTS.title, color: step.color, bold: true,
      });

      step.lines.forEach(function(line, j) {
        slide.addText(line, {
          x: 1.5, y: yBase + 0.4 + j * 0.3, w: 7.5, h: 0.28,
          fontSize: 11, fontFace: FONTS.body, color: COLORS.text,
          bullet: { type: "bullet", color: step.color },
        });
      });

      if (i < steps.length - 1) {
        slide.addShape(pptx.ShapeType.rect, {
          x: 0.73, y: yBase + 0.55, w: 0.03, h: 0.85,
          fill: { color: COLORS.tableBorder },
        });
        slide.addText("\u25BC", {
          x: 0.58, y: yBase + 1.05, w: 0.35, h: 0.35,
          fontSize: 12, color: COLORS.midGray, align: "center", valign: "middle",
        });
      }
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 6, TOTAL);
  }

  // ================================================================
  // Slide 7 - Configuration Parameters
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u914D\u7F6E\u53C2\u6570");

    var hdrOpts2 = { bold: true, color: COLORS.white, fill: { color: COLORS.tableHeaderBg }, fontFace: FONTS.title, fontSize: 12, align: "center", valign: "middle" };

    var headerRow = [
      { text: "\u53C2\u6570", options: hdrOpts2 },
      { text: "\u9ED8\u8BA4\u503C", options: hdrOpts2 },
      { text: "\u8BF4\u660E", options: hdrOpts2 },
    ];

    var dataRows = [
      ["asr_model", "paraformer-zh", "ASR \u6A21\u578B\u540D\u79F0"],
      ["llm_model", "qwen2.5:7b", "LLM \u6A21\u578B\u540D\u79F0"],
      ["max_chars", "42", "\u6BCF\u6761\u5B57\u5E55\u6700\u5927\u5B57\u7B26\u6570"],
      ["max_duration", "5000ms", "\u6BCF\u6761\u5B57\u5E55\u6700\u5927\u65F6\u957F"],
      ["weight_pause", "0.4", "\u97F3\u9891\u505C\u987F\u4FE1\u53F7\u6743\u91CD"],
      ["weight_nlp", "0.3", "NLP \u5206\u53E5\u4FE1\u53F7\u6743\u91CD"],
      ["weight_llm", "0.3", "LLM \u8BED\u4E49\u5206\u5272\u6743\u91CD"],
    ];

    var tableRows = [headerRow];
    dataRows.forEach(function(row, i) {
      var bg = i % 2 === 0 ? { color: COLORS.white } : { color: COLORS.tableAltRow };
      tableRows.push(
        row.map(function(cell, ci) {
          return {
            text: cell,
            options: {
              fontFace: ci === 0 ? "Consolas" : FONTS.body,
              fontSize: 11,
              color: COLORS.text,
              fill: bg,
              valign: "middle",
              align: ci === 0 ? "left" : "center",
            },
          };
        })
      );
    });

    slide.addTable(tableRows, {
      x: 1.0, y: 1.5, w: 8.0,
      colW: [2.2, 2.2, 3.6],
      rowH: [0.5, 0.48, 0.48, 0.48, 0.48, 0.48, 0.48, 0.48],
      border: { type: "solid", pt: 0.5, color: COLORS.tableBorder },
    });

    slide.addShape(pptx.ShapeType.roundRect, {
      x: 1.0, y: 5.8, w: 8.0, h: 0.8,
      rectRadius: 0.06,
      fill: { color: COLORS.lightTeal },
      line: { color: COLORS.secondary, width: 1 },
    });
    slide.addText("\u63D0\u793A\uFF1A\u6743\u91CD\u4E4B\u548C\u5E94\u4E3A 1.0\uFF0C\u505C\u987F\u4FE1\u53F7\u901A\u5E38\u6743\u91CD\u6700\u9AD8\u3002\u6240\u6709\u53C2\u6570\u5747\u53EF\u901A\u8FC7\u547D\u4EE4\u884C\u6216 Config \u5BF9\u8C61\u4FEE\u6539\u3002", {
      x: 1.2, y: 5.85, w: 7.6, h: 0.7,
      fontSize: 11, fontFace: FONTS.body, color: COLORS.text,
      valign: "middle",
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 7, TOTAL);
  }

  // ================================================================
  // Slide 8 - Usage
  // ================================================================
  {
    const slide = pptx.addSlide();
    slide.background = { color: COLORS.bg };
    addTitleBar(slide, pptx, "\u4F7F\u7528\u65B9\u5F0F");

    var methods = [
      {
        title: "\u547D\u4EE4\u884C (CLI)",
        color: COLORS.primary,
        code: "python -m semantic_subtitle.cli audio.mp3 --translate",
        desc: "\u652F\u6301 --translate, --dual, --no-pause, --no-llm \u7B49\u53C2\u6570",
      },
      {
        title: "GUI \u56FE\u5F62\u754C\u9762",
        color: "8E44AD",
        code: "python -m semantic_subtitle.gui",
        desc: "\u62D6\u62FD\u97F3\u9891\u6587\u4EF6\uFF0C\u4E00\u952E\u751F\u6210\u5B57\u5E55",
      },
      {
        title: "\u5FEB\u6377\u542F\u52A8",
        color: "27AE60",
        code: "\u53CC\u51FB \u542F\u52A8\u5B57\u5E55\u5DE5\u5177.bat",
        desc: "Windows \u4E00\u952E\u542F\u52A8 GUI\uFF0C\u65E0\u9700\u547D\u4EE4\u884C",
      },
    ];

    methods.forEach(function(m, i) {
      var yBase = 1.4 + i * 1.8;

      slide.addShape(pptx.ShapeType.roundRect, {
        x: 0.6, y: yBase, w: 2.0, h: 0.45,
        rectRadius: 0.06,
        fill: { color: m.color },
      });
      slide.addText(m.title, {
        x: 0.6, y: yBase, w: 2.0, h: 0.45,
        fontSize: 13, fontFace: FONTS.title, color: COLORS.white,
        bold: true, align: "center", valign: "middle",
      });

      slide.addShape(pptx.ShapeType.roundRect, {
        x: 0.6, y: yBase + 0.6, w: 8.8, h: 0.5,
        rectRadius: 0.04,
        fill: { color: "1E1E2E" },
      });
      slide.addText(m.code, {
        x: 0.8, y: yBase + 0.6, w: 8.4, h: 0.5,
        fontSize: 11, fontFace: "Consolas", color: "A6E3A1",
        valign: "middle",
      });

      slide.addText(m.desc, {
        x: 0.8, y: yBase + 1.15, w: 8.4, h: 0.35,
        fontSize: 10, fontFace: FONTS.body, color: COLORS.midGray,
      });
    });

    addFooterBar(slide, pptx);
    addSlideNumber(pptx, slide, 8, TOTAL);
  }

  // ========== Save ==========
  var outputPath = "z:\\buzz-main\\semantic_subtitle\\architecture.pptx";
  await pptx.writeFile({ fileName: outputPath });
  console.log("PPT generated: " + outputPath);
}

main().catch(function(err) {
  console.error("Failed to generate PPT:", err);
  process.exit(1);
});
