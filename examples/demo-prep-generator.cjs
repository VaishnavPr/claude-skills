#!/usr/bin/env node
/**
 * Demo Prep Document Generator
 *
 * Generic template for creating demo preparation documents.
 * Customize the CONFIG and DEMO_SECTIONS to match your demo.
 *
 * Usage:
 *   1. Start your dev server
 *   2. Edit CONFIG and DEMO_SECTIONS below
 *   3. Run: node demo-prep-generator.cjs
 *   4. Find documents on Desktop
 */

const { Document, Packer, Paragraph, TextRun, ImageRun,
        HeadingLevel, AlignmentType, PageBreak } = require('docx');
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');

// ╔════════════════════════════════════════════════════════════════╗
// ║                    CONFIGURATION - EDIT THIS                    ║
// ╚════════════════════════════════════════════════════════════════╝

const CONFIG = {
  // Document metadata
  title: 'Product Name',
  subtitle: 'POC Demo Guide',

  // Where to capture screenshots from
  baseUrl: 'http://localhost:3000',

  // Output location
  outputDir: process.env.HOME + '/Desktop',
  outputName: 'Demo_Prep_Guide',

  // Feedback questions for reviewers
  feedbackQuestions: [
    'Does the feature set meet your requirements?',
    'Are the demo flows clear and compelling?',
    'What additional features would you expect?',
    'Is the UI intuitive for the target audience?',
    'Any concerns or suggestions?',
  ],

  // Optional: Technical configuration to include
  // Set to null to omit this section
  technicalConfig: null,
  /* Example:
  technicalConfig: {
    'API Endpoint': {
      'URL': 'https://api.example.com',
      'Auth': 'Bearer token',
    },
    'Database': {
      'Host': 'db.example.com',
      'Port': '5432',
    },
  },
  */
};

// ╔════════════════════════════════════════════════════════════════╗
// ║                    DEMO SECTIONS - EDIT THIS                    ║
// ╚════════════════════════════════════════════════════════════════╝

const DEMO_SECTIONS = [
  {
    id: 'feature1',           // Unique identifier (used for screenshot filename)
    path: '/',                // URL path to capture (appended to baseUrl)
    title: 'Feature 1 - Main Dashboard',
    color: '2563eb',          // Accent color (hex without #)
    valueProp: 'Brief description of the value this feature provides to users.',
    steps: [
      'First action to demonstrate',
      'Second action showing key functionality',
      'Third action highlighting the result',
    ],
    talkingPoints: [
      'Key benefit or capability',
      'Another important point',
      'Integration or compatibility note',
    ],
    // Optional: capture additional screenshots for this section
    extraScreenshots: [],
    /* Example:
    extraScreenshots: [
      { id: 'feature1-settings', clickTab: 'Settings' },
      { id: 'feature1-advanced', clickSelector: '#advanced-btn' },
    ],
    */
  },
  {
    id: 'feature2',
    path: '/feature2',
    title: 'Feature 2 - Secondary Function',
    color: '7c3aed',
    valueProp: 'Description of the second feature and its benefits.',
    steps: [
      'Navigate to the feature',
      'Perform the main action',
      'Show the results',
    ],
    talkingPoints: [
      'Why this matters',
      'How it integrates with feature 1',
      'Performance or security benefits',
    ],
    extraScreenshots: [],
  },
  // Add more sections as needed...
];

// ╔════════════════════════════════════════════════════════════════╗
// ║                 IMPLEMENTATION - DON'T EDIT BELOW               ║
// ╚════════════════════════════════════════════════════════════════╝

async function captureScreenshots() {
  const browser = await chromium.launch();
  const screenshots = {};

  for (const section of DEMO_SECTIONS) {
    console.log(`  Capturing ${section.id}...`);
    const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });

    try {
      await page.goto(CONFIG.baseUrl + section.path, { timeout: 10000 });
      await page.waitForTimeout(500);

      const screenshotPath = `/tmp/demo-${section.id}.png`;
      await page.screenshot({ path: screenshotPath });
      screenshots[section.id] = {
        buffer: fs.readFileSync(screenshotPath),
        path: screenshotPath,
      };

      // Capture extra screenshots if defined
      if (section.extraScreenshots) {
        for (const extra of section.extraScreenshots) {
          console.log(`    Capturing ${extra.id}...`);

          if (extra.clickTab) {
            await page.getByRole('tab', { name: extra.clickTab }).click();
          } else if (extra.clickSelector) {
            await page.click(extra.clickSelector);
          }
          await page.waitForTimeout(500);

          const extraPath = `/tmp/demo-${extra.id}.png`;
          await page.screenshot({ path: extraPath, fullPage: extra.fullPage });
          screenshots[extra.id] = {
            buffer: fs.readFileSync(extraPath),
            path: extraPath,
          };
        }
      }
    } catch (err) {
      console.warn(`    Warning: Could not capture ${section.id}: ${err.message}`);
    }

    await page.close();
  }

  await browser.close();
  return screenshots;
}

async function generateDocx(screenshots) {
  const children = [
    // Title
    new Paragraph({
      children: [new TextRun({ text: CONFIG.title, bold: true, size: 56, color: '002d3d' })],
      heading: HeadingLevel.TITLE,
      alignment: AlignmentType.CENTER,
    }),
    new Paragraph({
      children: [new TextRun({ text: CONFIG.subtitle, bold: true, size: 40, color: '0066cc' })],
      alignment: AlignmentType.CENTER,
      spacing: { after: 600 },
    }),

    // Overview
    new Paragraph({
      children: [new TextRun({ text: 'Overview', bold: true, size: 32 })],
      spacing: { after: 200 },
    }),
    new Paragraph({
      text: `This document provides a walkthrough of the ${CONFIG.title} demo, including screenshots, step-by-step instructions, and key talking points.`,
      spacing: { after: 200 },
    }),

    // Table of contents
    new Paragraph({
      children: [new TextRun({ text: 'Demo Sections:', bold: true })],
      spacing: { before: 200, after: 100 },
    }),
  ];

  DEMO_SECTIONS.forEach((section, i) => {
    children.push(
      new Paragraph({
        text: `${i + 1}. ${section.title}`,
        spacing: { after: 60 },
      })
    );
  });

  // Demo sections
  for (const section of DEMO_SECTIONS) {
    children.push(
      new Paragraph({ children: [new PageBreak()] }),
      new Paragraph({
        children: [new TextRun({ text: section.title, bold: true, size: 32, color: section.color })],
        spacing: { after: 200 },
      }),
      new Paragraph({
        children: [
          new TextRun({ text: 'Value Proposition: ', bold: true }),
          new TextRun({ text: section.valueProp }),
        ],
        spacing: { after: 300 },
      }),
    );

    // Main screenshot
    if (screenshots[section.id]) {
      children.push(
        new Paragraph({
          children: [
            new ImageRun({
              data: screenshots[section.id].buffer,
              transformation: { width: 550, height: 310 },
              type: 'png',
            }),
          ],
          spacing: { after: 200 },
        })
      );
    }

    // Extra screenshots
    if (section.extraScreenshots) {
      for (const extra of section.extraScreenshots) {
        if (screenshots[extra.id]) {
          children.push(
            new Paragraph({
              children: [new TextRun({ text: extra.label || extra.id, bold: true })],
              spacing: { before: 200, after: 100 },
            }),
            new Paragraph({
              children: [
                new ImageRun({
                  data: screenshots[extra.id].buffer,
                  transformation: { width: 550, height: 310 },
                  type: 'png',
                }),
              ],
              spacing: { after: 200 },
            })
          );
        }
      }
    }

    // Demo steps
    children.push(
      new Paragraph({
        children: [new TextRun({ text: 'Demo Steps:', bold: true, size: 24 })],
        spacing: { before: 200, after: 100 },
      })
    );
    section.steps.forEach((step, i) => {
      children.push(new Paragraph({ text: `${i + 1}. ${step}`, spacing: { after: 60 } }));
    });

    // Talking points
    children.push(
      new Paragraph({
        children: [new TextRun({ text: 'Key Talking Points:', bold: true, size: 24 })],
        spacing: { before: 200, after: 100 },
      })
    );
    section.talkingPoints.forEach(point => {
      children.push(new Paragraph({ text: `• ${point}`, spacing: { after: 60 } }));
    });
  }

  // Technical configuration (if provided)
  if (CONFIG.technicalConfig) {
    children.push(
      new Paragraph({ children: [new PageBreak()] }),
      new Paragraph({
        children: [new TextRun({ text: 'Technical Configuration', bold: true, size: 32 })],
        spacing: { after: 200 },
      })
    );

    for (const [title, config] of Object.entries(CONFIG.technicalConfig)) {
      children.push(
        new Paragraph({
          children: [new TextRun({ text: `${title}:`, bold: true })],
          spacing: { before: 150, after: 80 },
        })
      );
      for (const [key, value] of Object.entries(config)) {
        children.push(
          new Paragraph({ text: `   ${key}: ${value}`, spacing: { after: 40 } })
        );
      }
    }
  }

  // Feedback questions
  children.push(
    new Paragraph({
      children: [new TextRun({ text: 'Questions for Feedback', bold: true, size: 32 })],
      spacing: { before: 400, after: 200 },
    })
  );
  CONFIG.feedbackQuestions.forEach((q, i) => {
    children.push(new Paragraph({ text: `${i + 1}. ${q}`, spacing: { after: 80 } }));
  });

  // Footer
  children.push(
    new Paragraph({
      children: [new TextRun({ text: `Generated: ${new Date().toLocaleDateString()}`, size: 18, color: '999999', italics: true })],
      alignment: AlignmentType.CENTER,
      spacing: { before: 400 },
    })
  );

  const doc = new Document({ sections: [{ children }] });
  const buffer = await Packer.toBuffer(doc);

  const outputPath = path.join(CONFIG.outputDir, `${CONFIG.outputName}.docx`);
  fs.writeFileSync(outputPath, buffer);
  console.log('Word document:', outputPath);
  return outputPath;
}

function generateHtml(screenshots) {
  const sectionsHtml = DEMO_SECTIONS.map(section => {
    const extraScreenshotsHtml = (section.extraScreenshots || [])
      .filter(extra => screenshots[extra.id])
      .map(extra => `
        <h3>${extra.label || extra.id}</h3>
        <img src="file://${screenshots[extra.id].path}" class="screenshot" alt="${extra.id}">
      `).join('');

    return `
      <h2>${section.title}</h2>
      <div class="demo-section" style="border-left: 5px solid #${section.color};">
        <div class="value-prop"><strong>Value Proposition:</strong> ${section.valueProp}</div>
        ${screenshots[section.id] ? `<img src="file://${screenshots[section.id].path}" class="screenshot" alt="${section.id}">` : ''}
        ${extraScreenshotsHtml}
        <h3>Demo Steps</h3>
        <div class="steps"><ol>${section.steps.map(s => `<li>${s}</li>`).join('')}</ol></div>
        <h3>Key Talking Points</h3>
        <div class="points"><ul>${section.talkingPoints.map(p => `<li>${p}</li>`).join('')}</ul></div>
      </div>
    `;
  }).join('');

  const techConfigHtml = CONFIG.technicalConfig ? `
    <h2>Technical Configuration</h2>
    <div class="tech-config">
      ${Object.entries(CONFIG.technicalConfig).map(([title, config]) => `
        <div class="config-box">
          <h4>${title}</h4>
          ${Object.entries(config).map(([k, v]) => `<code>${k}: ${v}</code>`).join('')}
        </div>
      `).join('')}
    </div>
  ` : '';

  const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>${CONFIG.title} - ${CONFIG.subtitle}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 900px; margin: 0 auto; padding: 40px 20px; line-height: 1.6; color: #333; }
    h1 { color: #002d3d; border-bottom: 3px solid #0066cc; padding-bottom: 10px; }
    h2 { color: #0066cc; margin-top: 40px; }
    .hero { text-align: center; margin-bottom: 40px; }
    .hero h1 { font-size: 2.5rem; border: none; margin-bottom: 0; }
    .hero .subtitle { color: #0066cc; font-size: 1.5rem; font-weight: bold; }
    .demo-section { border: 1px solid #e0e0e0; border-radius: 12px; padding: 25px; margin: 30px 0; page-break-inside: avoid; }
    .screenshot { max-width: 100%; border: 1px solid #ddd; border-radius: 8px; margin: 15px 0; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
    .steps, .points { background: #fafafa; padding: 15px 20px; border-radius: 8px; margin: 15px 0; }
    .steps li, .points li { margin: 8px 0; }
    .tech-config { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }
    .config-box { background: #f0f7ff; padding: 15px; border-radius: 8px; }
    .config-box h4 { margin-top: 0; color: #1e3a5f; }
    .config-box code { display: block; background: #e8f4f8; padding: 8px 12px; border-radius: 4px; margin: 5px 0; font-family: monospace; }
    .feedback { background: #fff9e6; border: 1px solid #ffd700; padding: 20px; border-radius: 8px; margin-top: 40px; }
    .feedback ol li { margin: 12px 0; }
    .value-prop { background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); padding: 12px 16px; border-radius: 6px; margin-bottom: 15px; }
    @media print { .demo-section { page-break-inside: avoid; } }
  </style>
</head>
<body>
  <div class="hero">
    <h1>${CONFIG.title}</h1>
    <div class="subtitle">${CONFIG.subtitle}</div>
  </div>

  <h2>Overview</h2>
  <p>This document provides a walkthrough of the ${CONFIG.title} demo, including screenshots, step-by-step instructions, and key talking points.</p>

  ${sectionsHtml}

  ${techConfigHtml}

  <div class="feedback">
    <h2 style="margin-top: 0;">Questions for Feedback</h2>
    <ol>${CONFIG.feedbackQuestions.map(q => `<li>${q}</li>`).join('')}</ol>
  </div>

  <p style="text-align: center; color: #999; margin-top: 40px; font-style: italic;">
    Generated: ${new Date().toLocaleDateString()}
  </p>
</body>
</html>`;

  const outputPath = path.join(CONFIG.outputDir, `${CONFIG.outputName}.html`);
  fs.writeFileSync(outputPath, html);
  console.log('HTML document:', outputPath);
  return outputPath;
}

async function main() {
  console.log(`${CONFIG.title} - Demo Prep Document Generator\n`);

  console.log('1. Capturing screenshots...');
  const screenshots = await captureScreenshots();

  console.log('\n2. Generating documents...');
  await generateDocx(screenshots);
  generateHtml(screenshots);

  console.log('\nDone! Check your Desktop for the documents.');
}

main().catch(err => {
  console.error('Error:', err.message);
  console.error('\nMake sure:');
  console.error('  1. Your dev server is running at', CONFIG.baseUrl);
  console.error('  2. Dependencies are installed: npm install docx playwright-core');
  process.exit(1);
});
