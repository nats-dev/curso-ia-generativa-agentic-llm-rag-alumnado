// Lanzador de DevAssist para la demo (sesión 14).
//
// Un doble clic en DevAssist.exe:
//   1. busca la carpeta del curso (la que tiene .venv y equipos\e1_devassist\app.py);
//   2. comprueba que el modelo configurado en el .env responde y, si el servidor del curso
//      no contesta, ofrece pasar al plan B local (granite4:micro en Ollama);
//   3. arranca Streamlit sin ventana de consola y espera a que esté listo;
//   4. abre el chat en una ventana propia de Edge o Chrome (modo aplicación, sin barra de direcciones);
//   5. al cerrar esa ventana, apaga Streamlit.
//
// No empaqueta Python: usa el .venv del repositorio, así que el .exe pesa unos KB y siempre
// ejecuta el código actual de la rama. Se compila con el csc.exe que trae Windows (ver construir.bat).
// Opciones: --planb (fuerza el plan B), --puerto N (por defecto 8501).
// Registro del arranque: %TEMP%\devassist_lanzador.log

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Windows.Forms;

static class DevAssist
{
    const string Titulo = "DevAssist · Atlántica Logística";
    const string UrlPlanB = "http://localhost:11434/v1";
    const string ModeloPlanB = "granite4:micro";

    static string registro = Path.Combine(Path.GetTempPath(), "devassist_lanzador.log");
    static readonly object cerrojo = new object();

    [STAThread]
    static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        File.WriteAllText(registro, "Lanzador DevAssist " + DateTime.Now + Environment.NewLine);

        bool forzarPlanB = false;
        int puerto = 8501;
        for (int i = 0; i < args.Length; i++)
        {
            if (args[i] == "--planb") forzarPlanB = true;
            else if (args[i] == "--puerto" && i + 1 < args.Length) int.TryParse(args[++i], out puerto);
        }
        string url = "http://localhost:" + puerto;

        string raiz = BuscarRaiz();
        if (raiz == null)
        {
            Error("No encuentro la carpeta del curso.\n\nDeja DevAssist.exe dentro del repositorio " +
                  "(por ejemplo en equipos\\e1_devassist) y comprueba que existe la carpeta .venv.");
            return 1;
        }
        Log("Raíz: " + raiz);

        // Si ya hay un DevAssist arrancado en ese puerto, solo abrimos la ventana.
        if (Responde(url + "/_stcore/health", 1500))
        {
            Log("Streamlit ya estaba arrancado: solo abro la ventana.");
            Process ventana = AbrirVentana(url);
            if (ventana != null) ventana.WaitForExit();
            return 0;
        }

        Dictionary<string, string> entorno = LeerEnv(Path.Combine(raiz, ".env"));
        if (!PrepararModelo(entorno, forzarPlanB)) return 0;

        Pantalla pantalla = new Pantalla();
        Process streamlit = null;
        bool listo = false;
        string fallo = null;

        pantalla.Shown += delegate
        {
            ThreadPool.QueueUserWorkItem(delegate
            {
                try
                {
                    streamlit = ArrancarStreamlit(raiz, puerto, entorno);
                    DateTime limite = DateTime.Now.AddSeconds(120);
                    while (DateTime.Now < limite)
                    {
                        if (streamlit.HasExited) { fallo = "Streamlit se ha cerrado al arrancar."; break; }
                        if (Responde(url + "/_stcore/health", 1500)) { listo = true; break; }
                        Thread.Sleep(500);
                    }
                    if (!listo && fallo == null) fallo = "Streamlit no ha respondido en 2 minutos.";
                }
                catch (Exception ex) { fallo = ex.Message; }
                pantalla.BeginInvoke((MethodInvoker)delegate { pantalla.Close(); });
            });
        };
        Application.Run(pantalla);

        if (!listo)
        {
            Apagar(streamlit);
            Error("No he podido arrancar DevAssist: " + fallo + "\n\nDetalles en:\n" + registro);
            return 1;
        }

        Process app = AbrirVentana(url);
        if (app != null)
        {
            app.WaitForExit();
        }
        else
        {
            // Sin Edge ni Chrome: navegador por defecto y una ventanita para cerrar.
            Process.Start(url);
            MessageBox.Show("DevAssist está abierto en el navegador.\n\nPulsa Aceptar para cerrarlo.",
                            Titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
        Apagar(streamlit);
        return 0;
    }

    // ---------- modelo ----------

    static bool PrepararModelo(Dictionary<string, string> entorno, bool forzarPlanB)
    {
        if (forzarPlanB) { UsarPlanB(entorno); return AsegurarOllama(); }

        string baseUrl = Valor(entorno, "LLM_BASE_URL", UrlPlanB).TrimEnd('/');
        string modelo = Valor(entorno, "CHAT_MODEL", "?");
        Log("Modelo configurado: " + modelo + " en " + baseUrl);
        bool local = baseUrl.Contains("localhost") || baseUrl.Contains("127.0.0.1");

        if (Responde(baseUrl + "/models", 4000, Valor(entorno, "LLM_API_KEY", ""))) return true;

        if (local) return AsegurarOllama();

        DialogResult r = MessageBox.Show(
            "El servidor del curso no responde (" + baseUrl + ").\n" +
            "¿Estás conectado a la red Tailscale?\n\n" +
            "Sí: usar el plan B local (" + ModeloPlanB + " en Ollama).\n" +
            "No: abrir igualmente con el servidor del curso.\n" +
            "Cancelar: no abrir DevAssist.",
            Titulo, MessageBoxButtons.YesNoCancel, MessageBoxIcon.Warning);
        if (r == DialogResult.Cancel) return false;
        if (r == DialogResult.Yes) { UsarPlanB(entorno); return AsegurarOllama(); }
        return true;
    }

    static void UsarPlanB(Dictionary<string, string> entorno)
    {
        entorno["LLM_BASE_URL"] = UrlPlanB;
        entorno["LLM_API_KEY"] = "ollama";
        entorno["CHAT_MODEL"] = ModeloPlanB;
        Log("Plan B: " + ModeloPlanB + " en " + UrlPlanB);
    }

    static bool AsegurarOllama()
    {
        if (Responde(UrlPlanB + "/models", 3000)) return true;
        Log("Ollama no responde: intento arrancarlo.");
        try
        {
            ProcessStartInfo psi = new ProcessStartInfo("ollama", "serve");
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            Process.Start(psi);
            for (int i = 0; i < 20; i++)
            {
                Thread.Sleep(500);
                if (Responde(UrlPlanB + "/models", 1500)) return true;
            }
        }
        catch (Exception ex) { Log("No se pudo arrancar Ollama: " + ex.Message); }
        return MessageBox.Show("Ollama no responde. Ábrelo y pulsa Aceptar, o Cancelar para salir.",
                               Titulo, MessageBoxButtons.OKCancel, MessageBoxIcon.Warning) == DialogResult.OK;
    }

    // ---------- Streamlit y ventana ----------

    static Process ArrancarStreamlit(string raiz, int puerto, Dictionary<string, string> entorno)
    {
        ProcessStartInfo psi = new ProcessStartInfo();
        psi.FileName = Path.Combine(raiz, ".venv\\Scripts\\python.exe");
        psi.Arguments = "-m streamlit run equipos\\e1_devassist\\app.py" +
                        " --server.headless true --server.port " + puerto +
                        " --browser.gatherUsageStats false --server.fileWatcherType none" +
                        " --theme.base light --theme.primaryColor \"#1F7BBF\"" +
                        " --client.toolbarMode minimal";
        psi.WorkingDirectory = raiz;
        psi.UseShellExecute = false;
        psi.CreateNoWindow = true;
        psi.RedirectStandardOutput = true;
        psi.RedirectStandardError = true;
        psi.StandardOutputEncoding = Encoding.UTF8;
        psi.StandardErrorEncoding = Encoding.UTF8;
        psi.EnvironmentVariables["PYTHONUTF8"] = "1";
        psi.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        // Solo pasamos lo que cambia el plan B; el resto lo lee el propio código del .env.
        foreach (string clave in new string[] { "LLM_BASE_URL", "LLM_API_KEY", "CHAT_MODEL" })
            if (entorno.ContainsKey(clave) && Environment.GetEnvironmentVariable(clave) == null)
                psi.EnvironmentVariables[clave] = entorno[clave];

        Process p = new Process();
        p.StartInfo = psi;
        p.OutputDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) Log(e.Data); };
        p.ErrorDataReceived += delegate(object s, DataReceivedEventArgs e) { if (e.Data != null) Log(e.Data); };
        p.Start();
        p.BeginOutputReadLine();
        p.BeginErrorReadLine();
        Log("Streamlit arrancado, PID " + p.Id);
        return p;
    }

    static Process AbrirVentana(string url)
    {
        string[] navegadores = {
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Microsoft\\Edge\\Application\\msedge.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Microsoft\\Edge\\Application\\msedge.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Google\\Chrome\\Application\\chrome.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Google\\Chrome\\Application\\chrome.exe"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Google\\Chrome\\Application\\chrome.exe"),
        };
        // Perfil propio: la ventana es un proceso aparte y sabemos cuándo se cierra.
        string perfil = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "DevAssistApp");
        foreach (string nav in navegadores)
        {
            if (!File.Exists(nav)) continue;
            ProcessStartInfo psi = new ProcessStartInfo(nav,
                "--app=" + url + " --user-data-dir=\"" + perfil + "\" --window-size=1280,860" +
                " --no-first-run --no-default-browser-check --disable-features=Translate");
            psi.UseShellExecute = false;
            Log("Ventana: " + nav);
            return Process.Start(psi);
        }
        return null;
    }

    static void Apagar(Process p)
    {
        if (p == null) return;
        try
        {
            if (p.HasExited) return;
            ProcessStartInfo psi = new ProcessStartInfo("taskkill", "/T /F /PID " + p.Id);
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            Process.Start(psi).WaitForExit(5000);
            Log("Streamlit apagado.");
        }
        catch (Exception ex) { Log("Error al apagar: " + ex.Message); }
    }

    // ---------- utilidades ----------

    static string BuscarRaiz()
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        while (dir != null)
        {
            if (File.Exists(Path.Combine(dir, ".venv\\Scripts\\python.exe")) &&
                File.Exists(Path.Combine(dir, "equipos\\e1_devassist\\app.py")))
                return dir;
            DirectoryInfo padre = Directory.GetParent(dir.TrimEnd('\\'));
            dir = padre == null ? null : padre.FullName;
        }
        return null;
    }

    static Dictionary<string, string> LeerEnv(string fichero)
    {
        Dictionary<string, string> d = new Dictionary<string, string>();
        if (File.Exists(fichero))
        {
            foreach (string linea in File.ReadAllLines(fichero))
            {
                string l = linea.Trim();
                if (l.Length == 0 || l.StartsWith("#") || !l.Contains("=")) continue;
                int i = l.IndexOf('=');
                d[l.Substring(0, i).Trim()] = l.Substring(i + 1).Trim().Trim('"', '\'');
            }
        }
        // Las variables de entorno mandan sobre el .env, igual que en comun.llm.
        foreach (string clave in new string[] { "LLM_BASE_URL", "LLM_API_KEY", "CHAT_MODEL" })
        {
            string v = Environment.GetEnvironmentVariable(clave);
            if (!string.IsNullOrEmpty(v)) d[clave] = v;
        }
        return d;
    }

    static string Valor(Dictionary<string, string> d, string clave, string porDefecto)
    {
        string v;
        return d.TryGetValue(clave, out v) && v.Length > 0 ? v : porDefecto;
    }

    static bool Responde(string url, int ms) { return Responde(url, ms, ""); }

    static bool Responde(string url, int ms, string clave)
    {
        try
        {
            HttpWebRequest req = (HttpWebRequest)WebRequest.Create(url);
            req.Timeout = ms;
            req.Proxy = null;
            if (clave.Length > 0) req.Headers["Authorization"] = "Bearer " + clave;
            using (req.GetResponse()) return true;
        }
        catch (WebException ex)
        {
            return ex.Response != null; // contesta aunque sea con error (401, 404…): está vivo
        }
        catch { return false; }
    }

    static void Log(string texto)
    {
        lock (cerrojo)
        {
            try { File.AppendAllText(registro, texto + Environment.NewLine, Encoding.UTF8); } catch { }
        }
    }

    static void Error(string texto)
    {
        Log("ERROR: " + texto);
        MessageBox.Show(texto, Titulo, MessageBoxButtons.OK, MessageBoxIcon.Error);
    }

    // Pantalla de arranque mientras Streamlit carga el agente y el índice.
    class Pantalla : Form
    {
        public Pantalla()
        {
            Text = Titulo;
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.CenterScreen;
            Size = new Size(460, 220);
            BackColor = Color.FromArgb(15, 52, 96);
            ShowInTaskbar = true;
            TopMost = true;
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            Label nombre = new Label();
            nombre.Text = "DevAssist";
            nombre.Font = new Font("Segoe UI Semibold", 26f);
            nombre.ForeColor = Color.White;
            nombre.AutoSize = true;
            nombre.Location = new Point(32, 34);

            Label lema = new Label();
            lema.Text = "Asistente de revisión de código · Atlántica Logística";
            lema.Font = new Font("Segoe UI", 10f);
            lema.ForeColor = Color.FromArgb(190, 215, 240);
            lema.AutoSize = true;
            lema.Location = new Point(36, 88);

            ProgressBar barra = new ProgressBar();
            barra.Style = ProgressBarStyle.Marquee;
            barra.MarqueeAnimationSpeed = 25;
            barra.Location = new Point(36, 138);
            barra.Size = new Size(388, 8);

            Label estado = new Label();
            estado.Text = "Arrancando el asistente…";
            estado.Font = new Font("Segoe UI", 9f);
            estado.ForeColor = Color.FromArgb(190, 215, 240);
            estado.AutoSize = true;
            estado.Location = new Point(36, 160);

            Controls.Add(nombre);
            Controls.Add(lema);
            Controls.Add(barra);
            Controls.Add(estado);
        }
    }
}
