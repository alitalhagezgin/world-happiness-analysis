import Plotly from "plotly.js-dist-min";
import { useEffect, useRef } from "react";

interface Props {
  data: Plotly.Data[];
  layout: Partial<Plotly.Layout>;
  height?: number;
  ariaLabel: string;
}

/** Thin wrapper around Plotly.react: re-renders in place when data or layout change. */
export function Plot({ data, layout, height = 380, ariaLabel }: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!ref.current) return;
    void Plotly.react(ref.current, data, { ...layout, height, autosize: true }, {
      responsive: true,
      displaylogo: false,
      scrollZoom: false,
      modeBarButtonsToRemove: ["select2d", "lasso2d", "autoScale2d", "toggleSpikelines"],
    });
  }, [data, layout, height]);

  useEffect(() => {
    const el = ref.current;
    return () => {
      if (el) Plotly.purge(el);
    };
  }, []);

  return <div ref={ref} className="plot" role="img" aria-label={ariaLabel} style={{ minHeight: height }} />;
}
