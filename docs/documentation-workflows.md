# Documentation workflows

Choose the task first. Each skill's instructions include current prerequisites, limitations, and detailed steps.

| Goal | Start with | Expected work |
| --- | --- | --- |
| Audit or update documentation against source | [doc-maintenance](skill-catalog.md#doc-maintenance) | Evidence-backed findings or focused edits |
| Improve reader paths and content types | [diataxis-docs](skill-catalog.md#diataxis-docs) | Map content to reader needs and identify gaps |
| Convert Sphinx documentation | [sphinx-to-zensical](skill-catalog.md#sphinx-to-zensical) | Inventory, conversion, reconciliation, and rendered review |
| Build or configure a documentation site | [zensical](skill-catalog.md#zensical) | Site configuration, authoring, and preview |
| Generate Fortran, C, or C++ API pages | [doxygen-zensical](skill-catalog.md#doxygen-zensical) | Doxygen extraction and generated reference review |
| Configure site CI and hosting | [zensical-ci-pages](skill-catalog.md#zensical-ci-pages) | Build and link checks, deployment configuration |
| Add a diagram | [mermaid-diagrams](skill-catalog.md#mermaid-diagrams) | Diagram source and validation guidance |

## A conversion request

Ask the agent to inventory the existing site, its source revision, audiences, pages, assets, references, URLs, and applicable API documentation. Agree on the intended reader paths and acceptance checks. During conversion, reconcile each item and compare claims with code. Review the rendered site, including API references, before treating a successful build as complete. Record unavailable tools and unresolved old-domain redirects.

For a maintenance review that does not request changes, ask for a report with evidence first. The [documentation maintenance guide](documentation-maintenance.md) describes its report and CI integration.
