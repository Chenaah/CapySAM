"""
Visualization Service - Generate and export visualizations
"""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from typing import List, Dict, Optional
import base64
from io import BytesIO
from pathlib import Path


class VisualizationService:
    """Generate visualizations from PIV analysis results"""
    
    @staticmethod
    def fig_to_base64(fig: plt.Figure) -> str:
        """
        Convert matplotlib figure to base64 string
        
        Args:
            fig: Matplotlib figure
            
        Returns:
            Base64 encoded PNG string
        """
        buffer = BytesIO()
        fig.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
        buffer.seek(0)
        
        img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
        plt.close(fig)
        
        return f"data:image/png;base64,{img_base64}"
    
    @staticmethod
    def save_fig(fig: plt.Figure, filepath: str, formats: List[str] = ['png', 'pdf']):
        """
        Save figure to file
        
        Args:
            fig: Matplotlib figure
            filepath: Output path (without extension)
            formats: List of formats to save
        """
        for fmt in formats:
            output_path = f"{filepath}.{fmt}"
            fig.savefig(output_path, dpi=300, bbox_inches='tight')
        
        plt.close(fig)
    
    @staticmethod
    def create_multi_region_plot(
        regions: List,
        region_labels: List[str],
        plot_function,
        plot_kwargs: Dict,
        grid_layout: Optional[tuple] = None
    ) -> plt.Figure:
        """
        Create multi-panel plot for all regions
        
        Args:
            regions: List of region dataframes
            region_labels: List of region labels
            plot_function: Function to generate each subplot
            plot_kwargs: Keyword arguments for plot function
            grid_layout: Optional (rows, cols) tuple
            
        Returns:
            Matplotlib figure
        """
        num_regions = len(regions)
        
        if grid_layout:
            n_rows, n_cols = grid_layout
        else:
            n_cols = int(np.ceil(np.sqrt(num_regions)))
            n_rows = int(np.ceil(num_regions / n_cols))
        
        fig = plt.figure(figsize=(n_cols * 3, n_rows * 3))
        gs = gridspec.GridSpec(n_rows, n_cols, figure=fig)
        
        for idx, (region_df, label) in enumerate(zip(regions, region_labels)):
            row = idx // n_cols
            col = idx % n_cols
            
            # Create appropriate subplot
            if 'polar' in str(plot_function.__name__).lower():
                ax = fig.add_subplot(gs[row, col], projection='polar')
            else:
                ax = fig.add_subplot(gs[row, col])
            
            # Generate plot
            plot_function(region_df, ax=ax, **plot_kwargs)
            ax.set_title(label, fontsize=8)
        
        plt.tight_layout()
        return fig
    
    @classmethod
    def generate_all_visualizations(
        cls,
        piv_analyzer,
        analysis_results: Dict,
        output_dir: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Generate all visualization types
        
        Args:
            piv_analyzer: PIVAnalyzer instance
            analysis_results: Analysis results from PIVAnalyzer
            output_dir: Optional directory to save files
            
        Returns:
            Dict mapping visualization type to base64 image
        """
        regions = analysis_results['regions']
        labels = analysis_results['labels']
        mask = analysis_results.get('mask')
        x_coords = analysis_results.get('x_coords')
        y_coords = analysis_results.get('y_coords')
        
        visualizations = {}
        
        # 1. Quiver plot
        quiver_fig = piv_analyzer.generate_quiver_plot(
            mask_overlay=mask,
            x_coords=x_coords,
            y_coords=y_coords
        )
        visualizations['quiver'] = cls.fig_to_base64(quiver_fig)
        
        if output_dir:
            cls.save_fig(quiver_fig, f"{output_dir}/quiver")
        
        # Calculate max magnitude for consistent scaling across all plots
        max_mag = piv_analyzer.df['mag_calc'].max() if 'mag_calc' in piv_analyzer.df.columns else None
        if max_mag is None:
            # Calculate if not already in dataframe
            max_mag = np.sqrt(piv_analyzer.df['u_avg']**2 + piv_analyzer.df['v_avg']**2).max()
        
        # 2. Polar rose plots (multi-panel) - now using polar heatmap
        polar_fig = cls.create_multi_region_plot(
            regions=regions,
            region_labels=labels,
            plot_function=piv_analyzer.generate_polar_rose_plot,
            plot_kwargs={'max_mag': max_mag, 'n_bins': 20}
        )
        visualizations['polar_rose'] = cls.fig_to_base64(polar_fig)
        
        if output_dir:
            cls.save_fig(polar_fig, f"{output_dir}/polar_rose")
        
        # 3. Magnitude plots (multi-panel)
        max_mag = piv_analyzer.df.mag_calc.max()
        mag_fig = cls.create_multi_region_plot(
            regions=regions,
            region_labels=labels,
            plot_function=piv_analyzer.generate_magnitude_plot,
            plot_kwargs={'max_mag': max_mag}
        )
        visualizations['magnitude'] = cls.fig_to_base64(mag_fig)
        
        if output_dir:
            cls.save_fig(mag_fig, f"{output_dir}/magnitude")
        
        return visualizations
    
    @classmethod
    def generate_individual_region_plots(
        cls,
        piv_analyzer,
        region_df,
        region_label: str
    ) -> Dict[str, str]:
        """
        Generate plots for a single region
        
        Args:
            piv_analyzer: PIVAnalyzer instance
            region_df: DataFrame for the region
            region_label: Label for the region
            
        Returns:
            Dict of visualization type to base64 image
        """
        visualizations = {}
        
        # Polar rose
        polar_fig, _ = piv_analyzer.generate_polar_rose_plot(region_df)
        if polar_fig:
            visualizations['polar_rose'] = cls.fig_to_base64(polar_fig)
        
        # Magnitude
        mag_fig, _ = piv_analyzer.generate_magnitude_plot(region_df)
        if mag_fig:
            visualizations['magnitude'] = cls.fig_to_base64(mag_fig)
        
        return visualizations
