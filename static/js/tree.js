/* 
  D3.js Parse Tree Visualizer
*/

let svg, g, zoom, lastTreeData;

function renderParseTree(treeData) {
  if (treeData) {
    lastTreeData = treeData;
  } else {
    treeData = lastTreeData;
  }

  const container = document.getElementById("tree-svg-container");
  container.innerHTML = ""; // Clear previous

  if (!treeData) return;

  const width = container.clientWidth || 600;
  const height = container.clientHeight || 400;

  // Setup SVG
  svg = d3.select("#tree-svg-container")
    .append("svg")
    .attr("width", "100%")
    .attr("height", "100%")
    .style("cursor", "grab");

  g = svg.append("g");

  // Setup Zoom & Pan Behavior
  zoom = d3.zoom()
    .scaleExtent([0.1, 3])
    .on("zoom", (event) => {
      g.attr("transform", event.transform);
    });

  svg.call(zoom);

  // Setup tree layout
  const treeLayout = d3.tree().nodeSize([60, 75]); // vertical and horizontal node gaps

  // Assigns parent, children, height, depth
  const root = d3.hierarchy(treeData);
  treeLayout(root);

  // Calculate the bounding box of the tree to center and scale it
  let minX = 0, maxX = 0;
  let minY = 0, maxY = 0;
  root.each(d => {
    if (d.x < minX) minX = d.x;
    if (d.x > maxX) maxX = d.x;
    if (d.y < minY) minY = d.y;
    if (d.y > maxY) maxY = d.y;
  });

  const treeWidth = maxX - minX;
  const treeHeight = maxY - minY;

  // Auto scale to fit
  const padding = 50;
  const scaleX = (width - padding * 2) / (treeWidth || 1);
  const scaleY = (height - padding * 2) / (treeHeight || 1);
  let scale = Math.min(scaleX, scaleY, 1.0); // max scale 1.0
  if (scale < 0.35) scale = 0.35; // don't scale down too much

  const midX = (minX + maxX) / 2;
  const translateX = width / 2 - midX * scale;
  const translateY = padding;

  const initialTransform = d3.zoomIdentity.translate(translateX, translateY).scale(scale);
  svg.call(zoom.transform, initialTransform);

  // Draw Links
  g.selectAll(".link")
    .data(root.links())
    .enter()
    .append("path")
    .attr("class", "link")
    .attr("d", d3.linkVertical()
      .x(d => d.x)
      .y(d => d.y)
    );

  // Draw Nodes
  const node = g.selectAll(".node")
    .data(root.descendants())
    .enter()
    .append("g")
    .attr("class", d => {
      let cls = "node";
      if (!d.children) {
        cls += " leaf";
        if (d.data.name === "ε") {
          cls += " epsilon";
        }
      }
      return cls;
    })
    .attr("transform", d => `translate(${d.x},${d.y})`);

  // Circle for nodes
  node.append("circle")
    .attr("r", 16);

  // Labels
  node.append("text")
    .attr("dy", ".35em")
    .attr("text-anchor", "middle")
    .text(d => d.data.name);

  // Bind Control Buttons
  document.getElementById("zoom-in-btn").onclick = () => {
    svg.transition().duration(200).call(zoom.scaleBy, 1.3);
  };

  document.getElementById("zoom-out-btn").onclick = () => {
    svg.transition().duration(200).call(zoom.scaleBy, 0.7);
  };

  document.getElementById("zoom-reset-btn").onclick = () => {
    svg.transition().duration(200).call(zoom.transform, initialTransform);
  };
}
