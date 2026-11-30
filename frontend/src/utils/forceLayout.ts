/**
 * The force layouts behind the asset and note graphs, without a canvas:
 * the simulation for a layout mode, and what part of the graph the
 * camera shows. d3-force starts from fixed positions and its own seeded
 * random source, so the same graph settles the same way every time
 * (the layout tests rely on it). Drawing only what the camera shows
 * keeps large graphs fluid: nodes, edges and labels outside the view
 * (with a margin) are skipped.
 */

import {
  forceCollide, forceLink, forceManyBody, forceRadial, forceSimulation, forceX, forceY,
  type Simulation, type SimulationLinkDatum, type SimulationNodeDatum,
} from 'd3-force'

export type ForceLayoutMode = 'force' | 'grouped' | 'radial'

export interface LayoutPoint extends SimulationNodeDatum {
  key:    string
  radius: number
}

export interface LayoutLine<P extends LayoutPoint> extends SimulationLinkDatum<P> {
  source: string | P
  target: string | P
}

export interface Camera {
  x: number
  y: number
  k: number
}

export interface Bounds {
  left:   number
  top:    number
  right:  number
  bottom: number
}

export const RING = 90

/**
 * Where each group's centre sits: on a circle, in a stable order.
 */
export function groupCentres(groups: string[]): Map<string, { x: number; y: number }> {
  const sorted = [...new Set(groups)].sort()
  const radius = Math.max(0, sorted.length - 1) * 60

  return new Map(sorted.map((group, index) => {
    const angle = (index / Math.max(1, sorted.length)) * Math.PI * 2

    return [group, { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius }]
  }))
}

/**
 * A simulation for `mode`: plain force, pulled to group centres, or
 * rings by level around the focus.
 */
export function buildSimulation<P extends LayoutPoint>(
  points: P[],
  lines: LayoutLine<P>[],
  mode: ForceLayoutMode,
  levelOf?: (point: P) => number,
  groupOf?: (point: P) => string | null,
): Simulation<P, LayoutLine<P>> {
  const simulation = forceSimulation<P, LayoutLine<P>>(points)
    .force('link', forceLink<P, LayoutLine<P>>(lines).id((point) => point.key).distance(54).strength(0.6))
    .force('charge', forceManyBody<P>().strength(-120).distanceMax(420))
    .force('collide', forceCollide<P>((point) => point.radius + 5))

  if (mode === 'radial' && levelOf) {
    simulation.force('radial', forceRadial<P>((point) => levelOf(point) * RING, 0, 0).strength(0.6))
  } else if (mode === 'grouped' && groupOf) {
    const centres = groupCentres(points.map((point) => groupOf(point) ?? ''))

    simulation
      .force('x', forceX<P>((point) => centres.get(groupOf(point) ?? '')?.x ?? 0).strength(0.18))
      .force('y', forceY<P>((point) => centres.get(groupOf(point) ?? '')?.y ?? 0).strength(0.18))
  } else {
    simulation.force('x', forceX<P>(0).strength(0.045)).force('y', forceY<P>(0).strength(0.045))
  }

  return simulation
}

/**
 * The world rectangle the camera shows, grown by `margin` screen pixels.
 */
export function viewBounds(camera: Camera, width: number, height: number, margin = 40): Bounds {
  return {
    left:   (-camera.x - margin) / camera.k,
    top:    (-camera.y - margin) / camera.k,
    right:  (width - camera.x + margin) / camera.k,
    bottom: (height - camera.y + margin) / camera.k,
  }
}

export function pointInView(x: number, y: number, radius: number, bounds: Bounds): boolean {
  return x + radius >= bounds.left && x - radius <= bounds.right && y + radius >= bounds.top && y - radius <= bounds.bottom
}

/**
 * Whether a segment may cross the view: false only when both ends lie
 * beyond the same edge, so no visible edge is ever skipped.
 */
export function lineInView(x1: number, y1: number, x2: number, y2: number, bounds: Bounds): boolean {
  return !(
    (x1 < bounds.left && x2 < bounds.left) || (x1 > bounds.right && x2 > bounds.right) ||
    (y1 < bounds.top && y2 < bounds.top) || (y1 > bounds.bottom && y2 > bounds.bottom)
  )
}
