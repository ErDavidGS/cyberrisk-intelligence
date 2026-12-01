import java.awt.image.BufferedImage;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;
import javax.swing.JComponent;
import javax.swing.JTable;
import javax.swing.SwingUtilities;
import javax.swing.tree.TreePath;
import org.apache.jmeter.NewDriver;
import org.apache.jmeter.gui.GuiPackage;
import org.apache.jmeter.gui.MainFrame;
import org.apache.jmeter.gui.tree.JMeterTreeNode;
import org.apache.jmeter.reporters.ResultCollector;
import org.apache.jmeter.save.CSVSaveService;
import org.apache.jmeter.visualizers.SummaryReport;

/** Open JMeter's native Summary Report and load an existing result file. */
public class CapturarResumen {
    public static void main(String[] args) throws Exception {
        if (args.length != 3 || !Files.isRegularFile(Path.of(args[1]))) {
            throw new IllegalArgumentException("Usage: CapturarResumen <plan.jmx> <results.jtl> <capture.png>");
        }
        try {
            NewDriver.main(new String[] {"-t", args[0], "-Jjmeter.laf=javax.swing.plaf.metal.MetalLookAndFeel"});
            MainFrame frame = null;
            for (int attempt = 0; attempt < 150 && frame == null; attempt++) {
                Thread.sleep(200);
                if (GuiPackage.getInstance() != null) {
                    MainFrame candidate = GuiPackage.getInstance().getMainFrame();
                    if (candidate != null && candidate.getTree().getRowCount() > 1) {
                        frame = candidate;
                    }
                }
            }
            if (frame == null) throw new IllegalStateException("JMeter window timed out");
            final MainFrame window = frame;
            SwingUtilities.invokeAndWait(() -> loadReport(window, args[1]));
            SwingUtilities.invokeAndWait(() -> capture(window, args[2]));
            System.exit(0);
        } catch (Exception exc) {
            exc.printStackTrace();
            System.exit(1);
        }
    }

    private static void loadReport(MainFrame frame, String jtl) {
        var tree = frame.getTree();
        var nodes = ((JMeterTreeNode) tree.getModel().getRoot()).depthFirstEnumeration();
        while (nodes.hasMoreElements()) {
            var node = (JMeterTreeNode) nodes.nextElement();
            if (node.getName().startsWith("Resumen JMeter")) {
                var path = new TreePath(node.getPath());
                tree.setSelectionPath(path);
                tree.scrollPathToVisible(path);
                var panel = (SummaryReport) GuiPackage.getInstance().getCurrentGui();
                panel.setFile(new File(jtl).getName());
                panel.clearData();
                var collector = new ResultCollector();
                try {
                    CSVSaveService.processSamples(new File(jtl).getAbsolutePath(), panel, collector);
                } catch (java.io.IOException exc) {
                    throw new java.io.UncheckedIOException(exc);
                }
                frame.setMainPanel(panel);
                frame.setSize(1366, 768);
                frame.validate();
                return;
            }
        }
        throw new IllegalStateException("The JMX does not contain the Summary Report node");
    }

    private static void capture(MainFrame frame, String destination) {
        JComponent content = frame.getRootPane();
        JTable results = table(content);
        if (results == null || results.getRowCount() < 2) {
            throw new IllegalStateException("JMeter results table rows: " + (results == null ? "not mounted" : results.getRowCount()));
        }
        var image = new BufferedImage(content.getWidth(), content.getHeight(), BufferedImage.TYPE_INT_RGB);
        var graphics = image.createGraphics();
        try {
            content.printAll(graphics);
            ImageIO.write(image, "png", new File(destination));
        } catch (java.io.IOException exc) {
            throw new java.io.UncheckedIOException(exc);
        } finally {
            graphics.dispose();
        }
        System.out.println("JMeter Summary Report rows: " + results.getRowCount());
    }

    private static JTable table(java.awt.Container parent) {
        for (var child : parent.getComponents()) {
            if (child instanceof JTable result) return result;
            if (child instanceof java.awt.Container container) {
                JTable result = table(container);
                if (result != null) return result;
            }
        }
        return null;
    }
}
