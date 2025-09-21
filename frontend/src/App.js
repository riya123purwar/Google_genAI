import React, { useState, useEffect } from 'react';
import './App.css';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { Progress } from './components/ui/progress';
import { Textarea } from './components/ui/textarea';
import { useToast } from './hooks/use-toast';
import { Toaster } from './components/ui/toaster';
import { 
  Upload, 
  FileText, 
  Users, 
  TrendingUp, 
  Brain, 
  CheckCircle, 
  Clock, 
  AlertCircle,
  BarChart3,
  MessageSquare,
  Star,
  Target,
  Zap,
  Activity
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const [stats, setStats] = useState({
    total_analyses: 0,
    active_analyses: 0,
    interviews_completed: 0,
    ai_agents_active: 5
  });
  const [memos, setMemos] = useState([]);
  const [loading, setLoading] = useState(true);
  const { toast } = useToast();

  useEffect(() => {
    fetchStats();
    fetchMemos();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const fetchMemos = async () => {
    try {
      const response = await axios.get(`${API}/memos`);
      setMemos(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching memos:', error);
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'document_uploaded': return 'bg-blue-500';
      case 'analysis_complete': return 'bg-yellow-500';
      case 'interview_pending': return 'bg-orange-500';
      case 'interview_complete': return 'bg-green-500';
      case 'memo_ready': return 'bg-emerald-500';
      case 'rejected': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'document_uploaded': return <Upload className="w-4 h-4" />;
      case 'analysis_complete': return <Brain className="w-4 h-4" />;
      case 'interview_pending': return <Clock className="w-4 h-4" />;
      case 'interview_complete': return <MessageSquare className="w-4 h-4" />;
      case 'memo_ready': return <CheckCircle className="w-4 h-4" />;
      case 'rejected': return <AlertCircle className="w-4 h-4" />;
      default: return <Activity className="w-4 h-4" />;
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      {/* Header */}
      <div className="border-b bg-white/70 backdrop-blur-sm sticky top-0 z-50">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-lg flex items-center justify-center">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">InvestMemo AI</h1>
                <p className="text-sm text-gray-600">Multi-Agent Investment Analysis Platform</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">
                <Zap className="w-3 h-3 mr-1" />
                {stats.ai_agents_active} AI Agents Active
              </Badge>
            </div>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="container mx-auto px-6 py-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Total Analyses</p>
                  <p className="text-3xl font-bold text-gray-900">{stats.total_analyses}</p>
                  <p className="text-xs text-gray-500 mt-1">All time</p>
                </div>
                <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                  <BarChart3 className="w-6 h-6 text-blue-600" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Active Analyses</p>
                  <p className="text-3xl font-bold text-gray-900">{stats.active_analyses}</p>
                  <p className="text-xs text-gray-500 mt-1">In progress</p>
                </div>
                <div className="w-12 h-12 bg-orange-100 rounded-full flex items-center justify-center">
                  <Activity className="w-6 h-6 text-orange-600" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Interviews Completed</p>
                  <p className="text-3xl font-bold text-gray-900">{stats.interviews_completed}</p>
                  <p className="text-xs text-gray-500 mt-1">This month</p>
                </div>
                <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
                  <MessageSquare className="w-6 h-6 text-green-600" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">AI Agents</p>
                  <p className="text-3xl font-bold text-gray-900">{stats.ai_agents_active}</p>
                  <p className="text-xs text-gray-500 mt-1">Active</p>
                </div>
                <div className="w-12 h-12 bg-purple-100 rounded-full flex items-center justify-center">
                  <Brain className="w-6 h-6 text-purple-600" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* AI Multi-Agent System Status */}
        <Card className="mb-8 bg-white/70 backdrop-blur-sm border-0 shadow-lg">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <Brain className="w-5 h-5 text-indigo-600" />
              <span>AI Multi-Agent System</span>
              <Badge className="bg-green-100 text-green-800 border-green-200">Online</Badge>
            </CardTitle>
            <CardDescription>
              {stats.ai_agents_active} AI Agents Active • Analysis • Research • Interview • Benchmark • Report
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">AI Processing</span>
                <span className="text-sm text-gray-500">85%</span>
              </div>
              <Progress value={85} className="h-2" />
            </div>
          </CardContent>
        </Card>

        {/* Recent Analyses */}
        <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-lg">
          <CardHeader>
            <CardTitle>Recent Analyses</CardTitle>
            <CardDescription>Latest investment memo analyses and their status</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-4">
                {[1, 2, 3].map((i) => (
                  <div key={i} className="animate-pulse">
                    <div className="h-16 bg-gray-200 rounded-lg"></div>
                  </div>
                ))}
              </div>
            ) : memos.length > 0 ? (
              <div className="space-y-4">
                {memos.slice(0, 5).map((memo) => (
                  <div key={memo.id} className="flex items-center justify-between p-4 border rounded-lg bg-white/50">
                    <div className="flex items-center space-x-4">
                      <div className={`w-10 h-10 rounded-full flex items-center justify-center ${getStatusColor(memo.status)}`}>
                        {getStatusIcon(memo.status)}
                      </div>
                      <div>
                        <h4 className="font-semibold text-gray-900">{memo.startup_name}</h4>
                        <p className="text-sm text-gray-600">Founder: {memo.founder_name} • {memo.sector}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <Badge variant="outline" className="mb-1">
                        {memo.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                      <p className="text-xs text-gray-500">
                        {new Date(memo.created_at).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <FileText className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600">No analyses yet. Upload your first document to get started.</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

const UploadDocument = () => {
  const [file, setFile] = useState(null);
  const [startupName, setStartupName] = useState('');
  const [founderName, setFounderName] = useState('');
  const [sector, setSector] = useState('');
  const [uploading, setUploading] = useState(false);
  const { toast } = useToast();

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file || !startupName || !founderName || !sector) {
      toast({
        title: "Missing Information",
        description: "Please fill all fields and select a file",
        variant: "destructive"
      });
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('startup_name', startupName);
    formData.append('founder_name', founderName);
    formData.append('sector', sector);

    try {
      const response = await axios.post(`${API}/upload-document`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      toast({
        title: "Document Uploaded Successfully",
        description: `Analysis started for ${startupName}. Check the dashboard for updates.`
      });

      // Reset form
      setFile(null);
      setStartupName('');
      setFounderName('');
      setSector('');
    } catch (error) {
      toast({
        title: "Upload Failed",
        description: error.response?.data?.detail || "Failed to upload document",
        variant: "destructive"
      });
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 p-6">
      <div className="container mx-auto max-w-2xl">
        <Card className="bg-white/70 backdrop-blur-sm border-0 shadow-xl">
          <CardHeader className="text-center pb-8">
            <CardTitle className="text-3xl font-bold text-gray-900 mb-2">
              Upload Investment Document
            </CardTitle>
            <CardDescription className="text-lg">
              Upload your startup document for AI-powered investment analysis
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleUpload} className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="startup">Startup Name</Label>
                <Input
                  id="startup"
                  value={startupName}
                  onChange={(e) => setStartupName(e.target.value)}
                  placeholder="Enter startup name"
                  className="h-12"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="founder">Founder Name</Label>
                <Input
                  id="founder"
                  value={founderName}
                  onChange={(e) => setFounderName(e.target.value)}
                  placeholder="Enter founder name"
                  className="h-12"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="sector">Sector</Label>
                <Select value={sector} onValueChange={setSector}>
                  <SelectTrigger className="h-12">
                    <SelectValue placeholder="Select sector" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="fintech">FinTech</SelectItem>
                    <SelectItem value="saas">SaaS</SelectItem>
                    <SelectItem value="healthcare">Healthcare</SelectItem>
                    <SelectItem value="ai">AI/ML</SelectItem>
                    <SelectItem value="consumer">Consumer</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="file">Document</Label>
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-blue-400 transition-colors">
                  <input
                    id="file"
                    type="file"
                    onChange={(e) => setFile(e.target.files[0])}
                    accept=".pdf,.doc,.docx,.txt"
                    className="hidden"
                  />
                  <label htmlFor="file" className="cursor-pointer">
                    <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                    <p className="text-lg font-medium text-gray-900 mb-2">
                      {file ? file.name : "Drop your document here"}
                    </p>
                    <p className="text-gray-600">
                      Support for PDF, DOC, DOCX, TXT files
                    </p>
                  </label>
                </div>
              </div>

              <Button
                type="submit"
                disabled={uploading}
                className="w-full h-12 text-lg font-semibold bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700"
              >
                {uploading ? (
                  <>
                    <Activity className="w-5 h-5 mr-2 animate-spin" />
                    Analyzing Document...
                  </>
                ) : (
                  <>
                    <Upload className="w-5 h-5 mr-2" />
                    Upload & Analyze
                  </>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

const SectorBenchmarks = () => {
  const [benchmarks, setBenchmarks] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchBenchmarks();
  }, []);

  const fetchBenchmarks = async () => {
    try {
      const response = await axios.get(`${API}/sector-benchmarks`);
      setBenchmarks(response.data.benchmarks);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching benchmarks:', error);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 p-6">
      <div className="container mx-auto">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Sector Benchmarks</h1>
          <p className="text-gray-600">Industry-specific performance metrics and benchmarks</p>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3, 4, 5].map((i) => (
              <Card key={i} className="animate-pulse">
                <CardContent className="p-6">
                  <div className="h-6 bg-gray-200 rounded mb-4"></div>
                  <div className="space-y-2">
                    <div className="h-4 bg-gray-200 rounded"></div>
                    <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {Object.entries(benchmarks).map(([sector, data]) => (
              <Card key={sector} className="bg-white/70 backdrop-blur-sm border-0 shadow-lg hover:shadow-xl transition-shadow">
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2 capitalize">
                    <Target className="w-5 h-5 text-indigo-600" />
                    <span>{sector}</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      {Object.entries(data).filter(([key]) => key !== 'key_metrics').map(([key, value]) => (
                        <div key={key} className="text-center p-3 bg-white/50 rounded-lg">
                          <p className="text-xs text-gray-600 capitalize mb-1">
                            {key.replace(/_/g, ' ')}
                          </p>
                          <p className="font-semibold text-gray-900">{value}</p>
                        </div>
                      ))}
                    </div>
                    
                    {data.key_metrics && (
                      <div>
                        <p className="text-sm font-medium text-gray-700 mb-2">Key Metrics:</p>
                        <div className="flex flex-wrap gap-1">
                          {data.key_metrics.map((metric, index) => (
                            <Badge key={index} variant="outline" className="text-xs">
                              {metric}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

const Navigation = ({ currentTab, setCurrentTab }) => (
  <div className="border-b bg-white/70 backdrop-blur-sm sticky top-0 z-50">
    <div className="container mx-auto px-6">
      <Tabs value={currentTab} onValueChange={setCurrentTab}>
        <TabsList className="grid w-full grid-cols-4 bg-transparent h-14">
          <TabsTrigger value="overview" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <BarChart3 className="w-4 h-4 mr-2" />
            Overview
          </TabsTrigger>
          <TabsTrigger value="upload" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <Upload className="w-4 h-4 mr-2" />
            Upload
          </TabsTrigger>
          <TabsTrigger value="analyses" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <FileText className="w-4 h-4 mr-2" />
            Analyses
          </TabsTrigger>
          <TabsTrigger value="benchmarks" className="data-[state=active]:bg-white data-[state=active]:shadow-sm">
            <Target className="w-4 h-4 mr-2" />
            Benchmarks
          </TabsTrigger>
        </TabsList>
      </Tabs>
    </div>
  </div>
);

function App() {
  const [currentTab, setCurrentTab] = useState('overview');

  return (
    <div className="App">
      <BrowserRouter>
        <Navigation currentTab={currentTab} setCurrentTab={setCurrentTab} />
        
        <Routes>
          <Route path="/" element={
            <Tabs value={currentTab} onValueChange={setCurrentTab}>
              <TabsContent value="overview">
                <Dashboard />
              </TabsContent>
              <TabsContent value="upload">
                <UploadDocument />
              </TabsContent>
              <TabsContent value="analyses">
                <Dashboard />
              </TabsContent>
              <TabsContent value="benchmarks">
                <SectorBenchmarks />
              </TabsContent>
            </Tabs>
          } />
        </Routes>
        
        <Toaster />
      </BrowserRouter>
    </div>
  );
}

export default App;