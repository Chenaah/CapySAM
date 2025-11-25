"""
PIV Analysis Service - Analyze PIV data with mask regions
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from typing import List, Tuple, Optional, Dict
import cv2


class PIVAnalyzer:
    """PIV data analysis with mask-based region support"""
    
    def __init__(self, piv_dataframe: pd.DataFrame):
        """
        Initialize PIV analyzer
        
        Args:
            piv_dataframe: DataFrame with columns: x, y, u_avg, v_avg, u_std, v_std
        """
        self.df = piv_dataframe.copy()
        
        # Calculate magnitude
        if 'mag_calc' not in self.df.columns:
            self.df['mag_calc'] = np.sqrt(self.df.u_avg**2 + self.df.v_avg**2)
        
        # Get data range
        self.xmin, self.xmax = self.df.x.min(), self.df.x.max()
        self.ymin, self.ymax = self.df.y.min(), self.df.y.max()
        self.xrange = self.xmax - self.xmin
        self.yrange = self.ymax - self.ymin
    
    @staticmethod
    def load_piv_from_file(filepath: str) -> pd.DataFrame:
        """
        Load PIV data from text file
        
        Args:
            filepath: Path to PIV file (space-separated)
            
        Returns:
            DataFrame with PIV data
        """
        cols = "x y u_avg v_avg u_std v_std".split()
        df = pd.read_csv(filepath, sep=' ', header=0, names=cols, index_col=False)
        return df
    
    def analyze_with_masks(
        self,
        mask_array: np.ndarray,
        mask_meanings: Optional[Dict[int, str]] = None
    ) -> Dict:
        """
        Analyze PIV data using mask regions
        
        Args:
            mask_array: 2D numpy array with integer mask values
            mask_meanings: Optional dict mapping mask values to region names
            
        Returns:
            Dictionary with regions and metadata
        """
        # Create coordinate arrays
        x_coords = np.linspace(self.xmin, self.xmax, mask_array.shape[1])
        y_coords = np.linspace(self.ymin, self.ymax, mask_array.shape[0])
        
        # Find unique mask values (excluding 0 = background)
        unique_masks = np.unique(mask_array)
        unique_masks = unique_masks[unique_masks != 0]
        
        # Default meanings
        if mask_meanings is None:
            mask_meanings = {
                1: "Background",
                2: "Healthy Tissue",
                3: "Graft Edge",
                4: "Graft Center",
                5: "Graft Inner Center",
                6: "Graft Core"
            }
        
        regions = []
        region_labels = []
        
        for mask_value in unique_masks:
            dfs = self._df_sub_mask(mask_array, mask_value, x_coords, y_coords)
            
            if len(dfs) > 0:
                regions.append(dfs)
                label = mask_meanings.get(mask_value, f"Region_{mask_value}")
                region_labels.append(label)
        
        return {
            'regions': regions,
            'labels': region_labels,
            'mask': mask_array,
            'x_coords': x_coords,
            'y_coords': y_coords,
            'type': 'mask',
            'num_regions': len(regions)
        }
    
    def _df_sub_mask(
        self,
        mask: np.ndarray,
        mask_value: int,
        x_coords: np.ndarray,
        y_coords: np.ndarray
    ) -> pd.DataFrame:
        """
        Filter dataframe by mask value at corresponding coordinates
        
        Args:
            mask: 2D mask array
            mask_value: Value to filter by
            x_coords: X coordinate array
            y_coords: Y coordinate array
            
        Returns:
            Filtered dataframe
        """
        # Find closest mask indices for each point
        mask_indices_x = np.searchsorted(x_coords, self.df.x.values, side='left')
        mask_indices_y = np.searchsorted(y_coords, self.df.y.values, side='left')
        
        # Clip to valid range
        mask_indices_x = np.clip(mask_indices_x, 0, mask.shape[1] - 1)
        mask_indices_y = np.clip(mask_indices_y, 0, mask.shape[0] - 1)
        
        # Get mask values for each point
        point_mask_values = mask[mask_indices_y, mask_indices_x]
        
        return self.df[point_mask_values == mask_value]
    
    @staticmethod
    def create_hybrid_mask(
        tissue_mask: np.ndarray,
        graft_mask: np.ndarray,
        erosion_iterations: List[int] = [30, 60, 90]
    ) -> np.ndarray:
        """
        Create hybrid mask with multiple graft regions
        
        Args:
            tissue_mask: Binary mask of tissue
            graft_mask: Binary mask of graft
            erosion_iterations: List of erosion iterations for each layer
            
        Returns:
            Integer mask with different regions
        """
        # Ensure binary
        tissue_mask = tissue_mask.astype(np.uint8)
        graft_mask = graft_mask.astype(np.uint8)
        
        # Healthy tissue (not graft)
        healthy_tissue = tissue_mask - graft_mask
        
        # Erosion kernel
        kernel = np.ones((3, 3), np.uint8)
        
        # Progressive erosions
        eroded_masks = [graft_mask]
        for iterations in erosion_iterations:
            eroded = cv2.erode(graft_mask, kernel, iterations=iterations)
            eroded_masks.append(eroded)
        
        # Create layers by subtraction
        graft_edge = eroded_masks[0] - eroded_masks[1]
        graft_center = eroded_masks[1] - eroded_masks[2]
        graft_inner = eroded_masks[2] - eroded_masks[3]
        graft_core = eroded_masks[3]
        
        # Combine into single mask with unique values
        hybrid_mask = np.zeros_like(tissue_mask)
        hybrid_mask[tissue_mask == 0] = 1  # Background
        hybrid_mask[healthy_tissue == 1] = 2  # Healthy tissue
        hybrid_mask[graft_edge == 1] = 3  # Graft edge
        hybrid_mask[graft_center == 1] = 4  # Graft center
        hybrid_mask[graft_inner == 1] = 5  # Graft inner
        hybrid_mask[graft_core == 1] = 6  # Graft core
        
        return hybrid_mask
    
    def generate_quiver_plot(
        self,
        mask_overlay: Optional[np.ndarray] = None,
        x_coords: Optional[np.ndarray] = None,
        y_coords: Optional[np.ndarray] = None
    ) -> plt.Figure:
        """
        Generate quiver plot with optional mask overlay
        
        Args:
            mask_overlay: Optional mask for overlay
            x_coords: X coordinates for mask
            y_coords: Y coordinates for mask
            
        Returns:
            Matplotlib figure
        """
        x, y = self.df.x, self.df.y
        u, v = self.df.u_avg, self.df.v_avg
        mag = self.df.mag_calc
        
        fig_aspect = self.xrange / self.yrange
        fig, ax = plt.subplots(figsize=(8, 8 / fig_aspect))
        ax.axis('equal')
        
        # Contour plot
        contour = ax.tricontourf(x, y, mag, levels=10, cmap='jet', vmin=0)
        fig.colorbar(contour, label='Magnitude')
        
        # Subsample for quiver if too many points
        if len(x) > 3000:
            sample_indices = np.random.choice(len(x), size=3000, replace=False)
            x_sub, y_sub = x.iloc[sample_indices], y.iloc[sample_indices]
            u_sub, v_sub = u.iloc[sample_indices], v.iloc[sample_indices]
        else:
            x_sub, y_sub, u_sub, v_sub = x, y, u, v
        
        ax.quiver(x_sub, y_sub, u_sub, v_sub, width=0.005, scale=50, color='black')
        
        # Add mask overlay
        if mask_overlay is not None and x_coords is not None and y_coords is not None:
            # Mask is already flipped to match PIV coordinates in analysis.py
            X, Y = np.meshgrid(x_coords, y_coords)
            ax.contour(X, Y, mask_overlay, levels=np.unique(mask_overlay),
                      colors='white', linewidths=2)
            ax.contour(X, Y, mask_overlay, levels=np.unique(mask_overlay),
                      colors='black', linewidths=1, linestyles='dotted')
        
        plt.tight_layout()
        return fig
    
    def generate_polar_rose_plot(
        self,
        region_df: pd.DataFrame,
        ax: Optional[plt.Axes] = None,
        max_mag: Optional[float] = None,
        n_bins: int = 20
    ) -> Tuple[Optional[plt.Figure], plt.Axes]:
        """
        Generate polar heatmap magnitude plot for a region (polar_heatmap_mag_plot from notebook)
        
        Args:
            region_df: DataFrame for specific region
            ax: Optional existing axes (polar projection)
            max_mag: Maximum magnitude for radial bins
            n_bins: Number of bins for histogram
            
        Returns:
            (Figure, Axes) tuple
        """
        if ax is None:
            fig = plt.figure(figsize=(6, 6))
            ax = fig.add_subplot(111, polar=True)
            created_fig = fig
        else:
            fig = ax.figure
            created_fig = None
        
        u, v = region_df.u_avg, region_df.v_avg
        mags = np.sqrt(u**2 + v**2)
        
        # Calculate angles (adjust to start at top, go clockwise)
        angles = np.arctan2(v, u) * -1 - np.pi / 2 + np.pi
        angles = (angles + 2 * np.pi) % (2 * np.pi)  # wrap to [0, 2π)
        
        # Use provided max_mag or calculate from data
        if max_mag is None:
            max_mag = mags.max()
        
        # Define histogram bins
        r_bins = np.linspace(0, max_mag, n_bins)
        theta_bins = np.linspace(0, 2*np.pi, n_bins)
        
        # 2D histogram
        H, theta_edges, r_edges = np.histogram2d(angles, mags, bins=[theta_bins, r_bins])
        
        # Meshgrid for plotting
        Theta, R = np.meshgrid(theta_edges, r_edges, indexing='ij')
        
        # Plot polar heatmap
        c = ax.pcolormesh(Theta, R, H, cmap='plasma')
        
        # Add colorbar only if we created a new figure
        if created_fig:
            fig.colorbar(c, label='Counts')
        
        # Style
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)  # clockwise
        
        return (created_fig, ax) if created_fig else (None, ax)
    
    def generate_magnitude_plot(
        self,
        region_df: pd.DataFrame,
        max_mag: Optional[float] = None,
        ax: Optional[plt.Axes] = None
    ) -> Tuple[Optional[plt.Figure], plt.Axes]:
        """
        Generate magnitude histogram
        
        Args:
            region_df: DataFrame for specific region
            max_mag: Maximum magnitude for binning
            ax: Optional existing axes
            
        Returns:
            (Figure, Axes) tuple
        """
        mag = np.sqrt(region_df.u_avg**2 + region_df.v_avg**2)
        
        if max_mag is None:
            max_mag = self.df.mag_calc.max()
        
        n_bins = 20
        bin_edges = np.linspace(0, max_mag, n_bins + 1)
        hist, _ = np.histogram(mag, bins=bin_edges)
        bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
        
        created_fig = None
        if ax is None:
            fig, ax = plt.subplots(figsize=(8, 6))
            created_fig = fig
        else:
            fig = ax.figure
        
        ax.bar(bin_centers, hist, width=np.diff(bin_edges),
               color='dodgerblue', edgecolor='black', align='center')
        
        ax.set_yscale('log')
        ax.set_xlim(bin_edges[0], bin_edges[-1])
        ax.set_ylim(1, hist.max() * 1.1)
        
        # Mean line
        ax.vlines(mag.mean(), 0, hist.max() * 1.1,
                 color='red', linestyle='--', label=f'μ: {mag.mean():.2f}')
        
        ax.set_title(f"μ: {mag.mean():.2f}\nσ: {mag.std():.2f}",
                    y=0.75, x=0.75)
        ax.legend()
        
        return (created_fig, ax) if created_fig else (None, ax)
