# Pattern for plotting lazy data

**Confirm.** Time plot construction, data selection or reduction, materialization, figure drawing, and export as applicable. Capture task activity and client memory through drawing or saving because some renderers defer work.

**Change.** Select only the displayed variables and domain before materializing data. Reduce on workers when the reduction preserves the requested display, and reuse bounded prepared data across panels when appropriate. Evaluate sampling, aggregation, or rasterization against the presentation requirements. Close figures when their lifetime ends.

**Verify.** Compare plotted data, projection and extent, normalization and color scale, masks, and important extrema or rare events. Use comparable renderer settings and output dimensions, and measure end-to-end time and client memory through export. Check deterministic sampling when sampling is part of the contract.
