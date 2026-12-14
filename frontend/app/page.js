'use client'

import { useState, useEffect } from 'react'
import { Upload, Mic, FileText, Download, Activity, Stethoscope, AlertCircle, CheckCircle2, Loader2, Volume2, Image as ImageIcon } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Progress } from '@/components/ui/progress'
import { Separator } from '@/components/ui/separator'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Image from 'next/image'
import { toast } from 'sonner'

const MAX_FILE_SIZE = 10 * 1024 * 1024
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/bmp']
const API_BASE = '/api/backend'

export default function PneumoniaDetectionApp() {
  const [selectedImage, setSelectedImage] = useState(null)
  const [imagePreview, setImagePreview] = useState(null)
  const [symptoms, setSymptoms] = useState('')
  const [prediction, setPrediction] = useState(null)
  const [confidence, setConfidence] = useState(0)
  const [loading, setLoading] = useState(false)
  const [heatmapUrl, setHeatmapUrl] = useState(null)
  const [voiceEnabled, setVoiceEnabled] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)

  
  const [symptomsList, setSymptomsList] = useState({
    fever: false,
    cough: false,
    shortnessOfBreath: false,
    chestPain: false,
    fatigue: false,
    rapidBreathing: false
  })

  const handleImageUpload = (e) => {
    const file = e.target.files?.[0]
    if (!file) return

    if (!ALLOWED_TYPES.includes(file.type)) {
      toast.error('Invalid file type', { description: 'Please upload a JPG, PNG, WebP, or BMP image.' })
      e.target.value = ''
      return
    }

    if (file.size > MAX_FILE_SIZE) {
      toast.error('File too large', { description: `Maximum file size is ${MAX_FILE_SIZE / (1024 * 1024)}MB. Your file is ${(file.size / (1024 * 1024)).toFixed(1)}MB.` })
      e.target.value = ''
      return
    }

    setSelectedImage(file)
    const reader = new FileReader()
    reader.onloadend = () => {
      setImagePreview(reader.result)
    }
    reader.onerror = () => {
      toast.error('Failed to read file', { description: 'Could not process the uploaded image.' })
    }
    reader.readAsDataURL(file)
   
    setPrediction(null)
    setConfidence(0)
    setHeatmapUrl(null)
  }

  const handleSymptomChange = (symptom) => {
    setSymptomsList(prev => ({
      ...prev,
      [symptom]: !prev[symptom]
    }))
  }

  const speakResult = (text) => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.rate = 0.9
      utterance.pitch = 1
      utterance.volume = 1
      window.speechSynthesis.speak(utterance)
    }
  }

  const analyzePneumonia = async () => {
    if (!selectedImage) {
      toast.warning('No image selected', { description: 'Please upload an X-ray image first.' })
      return
    }

    setLoading(true)
    setAnalyzing(true)

    const formData = new FormData()
    formData.append('xray', selectedImage)
    formData.append('symptoms', JSON.stringify(symptomsList))
    formData.append('additionalNotes', symptoms)

    try {
      const response = await fetch(`${API_BASE}/predict/`, {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        let errorMsg = 'Analysis failed'
        try {
          const errorData = await response.json()
          errorMsg = errorData.detail || errorData.message || errorMsg
        } catch {}
        throw new Error(errorMsg)
      }

      const data = await response.json()

      if (data.status === 'error') {
        throw new Error(data.message || 'Analysis returned an error')
      }
     
      setPrediction(data.prediction)
      setConfidence(data.confidence || 0)
      setHeatmapUrl(data.heatmapUrl || null)

      if (voiceEnabled) {
        const resultText = `The analysis is complete., ${data.prediction.replace(/[\n#]/g, ' ')}, with a confidence level of ${data.confidence} percent.`
        speakResult(resultText)
      }
    } catch (error) {
      console.error('Error analyzing X-ray:', error)
      const msg = error.message || 'Failed to analyze X-ray. Please make sure your backend is running.'
      toast.error('Analysis failed', { description: msg })
    } finally {
      setLoading(false)
      setAnalyzing(false)
    }
  }

  const downloadPDFReport = async () => {
    if (!prediction) {
      toast.warning('No prediction available', { description: 'Run an analysis first before downloading a report.' })
      return
    }

    try {
      const selectedSymptoms = Object.keys(symptomsList).filter((k) => symptomsList[k])

      const response = await fetch(`${API_BASE}/generate-pdf/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          prediction,
          confidence,
          symptomsDetected: selectedSymptoms,
          additionalNotes: symptoms
        })
      })

      if (!response.ok) {
        let errorMsg = 'PDF generation failed'
        try {
          const errorData = await response.json()
          errorMsg = errorData.detail || errorData.message || errorMsg
        } catch {}
        throw new Error(errorMsg)
      }

      const contentType = response.headers.get('content-type') || ''
      if (!contentType.includes('application/pdf')) {
        throw new Error('Server did not return a PDF file.')
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url

      const disposition = response.headers.get('content-disposition')
      const filenameMatch = disposition?.match(/filename=(.+)/)
      a.download = filenameMatch ? filenameMatch[1] : `pneumonia-report-${Date.now()}.pdf`

      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      toast.success('Report downloaded', { description: 'Your PDF report has been saved.' })
    } catch (error) {
      console.error('Error downloading PDF:', error)
      toast.error('PDF download failed', { description: error.message || 'Please make sure your backend is running.' })
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 shadow-sm">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-600 rounded-lg">
                <Stethoscope className="h-8 w-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">Pneumonia Detection AI</h1>
                <p className="text-sm text-gray-600">CNN-Based Chest X-Ray Analysis System</p>
              </div>
            </div>
            <Badge variant="outline" className="text-blue-600 border-blue-600">
              <Activity className="h-3 w-3 mr-1" />
              Smart Medical Diagnosis
            </Badge>
          </div>
        </div>
      </header>

   
      <main className="container mx-auto px-4 py-8">
        <div className="grid lg:grid-cols-2 gap-8">
         
          <div className="space-y-6">
            <Card className="border-2 border-dashed hover:border-blue-500 transition-colors">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Upload className="h-5 w-5" />
                  Upload Chest X-Ray
                </CardTitle>
                <CardDescription>
                  Upload a chest X-ray image for pneumonia detection (JPG, PNG)
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-center w-full">
                    <label className="flex flex-col items-center justify-center w-full h-64 border-2 border-gray-300 border-dashed rounded-lg cursor-pointer bg-gray-50 hover:bg-gray-100 transition-colors">
                      {imagePreview ? (
                        <div className="relative w-full h-full">
                          <img
                            src={imagePreview}
                            alt="X-ray preview"
                            className="w-full h-full object-contain rounded-lg"
                          />
                        </div>
                      ) : (
                        <div className="flex flex-col items-center justify-center pt-5 pb-6">
                          <ImageIcon className="w-12 h-12 mb-3 text-gray-400" />
                          <p className="mb-2 text-sm text-gray-500">
                            <span className="font-semibold">Click to upload</span> or drag and drop
                          </p>
                          <p className="text-xs text-gray-500">PNG, JPG (MAX. 10MB)</p>
                        </div>
                      )}
                      <input
                        type="file"
                        className="hidden"
                        accept="image/*"
                        onChange={handleImageUpload}
                      />
                    </label>
                  </div>
                  {selectedImage && (
                    <div className="flex items-center gap-2 text-sm text-green-600">
                      <CheckCircle2 className="h-4 w-4" />
                      {selectedImage.name}
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

          
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="h-5 w-5" />
                  Patient Symptoms
                </CardTitle>
                <CardDescription>
                  Select symptoms to enhance diagnosis accuracy
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    {[
                      { key: 'fever', label: 'Fever' },
                      { key: 'cough', label: 'Cough' },
                      { key: 'shortnessOfBreath', label: 'Shortness of Breath' },
                      { key: 'chestPain', label: 'Chest Pain' },
                      { key: 'fatigue', label: 'Fatigue' },
                      { key: 'rapidBreathing', label: 'Rapid Breathing' }
                    ].map((symptom) => (
                      <div key={symptom.key} className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          id={symptom.key}
                          checked={symptomsList[symptom.key]}
                          onChange={() => handleSymptomChange(symptom.key)}
                          className="h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                        />
                        <Label htmlFor={symptom.key} className="text-sm font-medium cursor-pointer">
                          {symptom.label}
                        </Label>
                      </div>
                    ))}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="additional-notes">Additional Notes</Label>
                    <Textarea
                      id="additional-notes"
                      placeholder="Enter any additional symptoms or observations..."
                      value={symptoms}
                      onChange={(e) => setSymptoms(e.target.value)}
                      className="min-h-[100px]"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

         
            <Card>
              <CardContent className="pt-6">
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="voice-toggle" className="flex items-center gap-2 cursor-pointer">
                      <Volume2 className="h-4 w-4" />
                      Enable Voice Output
                    </Label>
                    <input
                      type="checkbox"
                      id="voice-toggle"
                      checked={voiceEnabled}
                      onChange={(e) => setVoiceEnabled(e.target.checked)}
                      className="h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                    />
                  </div>

                  <Button
                    onClick={analyzePneumonia}
                    disabled={!selectedImage || loading}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white"
                    size="lg"
                  >
                    {loading ? (
                      <>
                        <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                        Analyzing X-Ray...
                      </>
                    ) : (
                      <>
                        <Activity className="mr-2 h-5 w-5" />
                        Analyze X-Ray
                      </>
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>

         
          <div className="space-y-6">
           
            {prediction ? (
              <Card className="border-2 border-blue-500 bg-blue-50">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-6 w-6 text-blue-600" />
                    Diagnosis Result
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {/* Markdown Rendered Prediction */}
                    <div className="bg-white p-4 rounded-lg border border-gray-300 prose prose-sm max-w-none overflow-y-auto max-h-96">
                      <ReactMarkdown
                        components={{
                          h1: ({ node, ...props }) => <h1 className="text-2xl font-bold mt-4 mb-2 text-gray-900" {...props} />,
                          h2: ({ node, ...props }) => <h2 className="text-xl font-bold mt-3 mb-2 text-blue-700" {...props} />,
                          h3: ({ node, ...props }) => <h3 className="text-lg font-semibold mt-2 mb-1 text-blue-600" {...props} />,
                          h4: ({ node, ...props }) => <h4 className="text-base font-semibold mt-2 mb-1 text-gray-800" {...props} />,
                          p: ({ node, ...props }) => <p className="text-sm text-gray-700 mb-2 leading-relaxed" {...props} />,
                          ul: ({ node, ...props }) => <ul className="list-disc list-inside text-sm text-gray-700 mb-2 ml-2 space-y-1" {...props} />,
                          ol: ({ node, ...props }) => <ol className="list-decimal list-inside text-sm text-gray-700 mb-2 ml-2 space-y-1" {...props} />,
                          li: ({ node, ...props }) => <li className="text-sm text-gray-700" {...props} />,
                          strong: ({ node, ...props }) => <strong className="font-bold text-gray-900" {...props} />,
                          em: ({ node, ...props }) => <em className="italic text-gray-700" {...props} />,
                          code: ({ node, ...props }) => <code className="bg-gray-100 px-2 py-1 rounded text-xs font-mono text-gray-900" {...props} />,
                          blockquote: ({ node, ...props }) => <blockquote className="border-l-4 border-blue-500 pl-4 italic text-gray-600 my-2 bg-blue-50 py-2 pr-4" {...props} />,
                        }}
                      >
                        {prediction}
                      </ReactMarkdown>
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <Label className="text-base font-semibold">Confidence Level</Label>
                        <span className="text-2xl font-bold text-blue-600">{confidence}%</span>
                      </div>
                      <Progress value={confidence} className="h-3" />
                      <p className="text-xs text-gray-600">
                        Model confidence in prediction accuracy
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card className="border-2 border-gray-200">
                <CardHeader>
                  <CardTitle>Awaiting Analysis</CardTitle>
                  <CardDescription>
                    Upload an X-ray image and click "Analyze X-Ray" to get started
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-col items-center justify-center py-12 text-gray-400">
                    <Activity className="h-16 w-16 mb-4" />
                    <p className="text-center">No results yet</p>
                  </div>
                </CardContent>
              </Card>
            )}

            
            {heatmapUrl && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ImageIcon className="h-5 w-5" />
                    Affected Area Heatmap
                  </CardTitle>
                  <CardDescription>
                    Highlighted regions showing potential pneumonia affected areas
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="relative w-full h-64 bg-gray-100 rounded-lg overflow-hidden">
                    <img
                      src={heatmapUrl}
                      alt="Heatmap"
                      className="w-full h-full object-contain"
                    />
                  </div>
                </CardContent>
              </Card>
            )}

          
            {prediction && (
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Generate Report
                  </CardTitle>
                  <CardDescription>
                    Download a detailed PDF report with QR code
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Button
                    onClick={downloadPDFReport}
                    variant="outline"
                    className="w-full border-blue-600 text-blue-600 hover:bg-blue-50"
                    size="lg"
                  >
                    <Download className="mr-2 h-5 w-5" />
                    Download PDF Report
                  </Button>
                </CardContent>
              </Card>
            )}

            
            <Card className="bg-blue-50 border-blue-200">
              <CardHeader>
                <CardTitle className="text-lg">About This System</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                <p className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                  <span>CNN-based deep learning model for high accuracy detection</span>
                </p>
                <p className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                  <span>Real-time analysis with confidence scoring</span>
                </p>
                <p className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                  <span>Symptom-based enhanced diagnosis</span>
                </p>
                <p className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                  <span>Downloadable reports with QR codes</span>
                </p>
                <Separator className="my-2" />
                <p className="text-xs text-gray-600 italic">
                  ⚠️ This is an AI-assisted diagnostic tool. Always consult with qualified healthcare professionals for medical decisions.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>

      <footer className="bg-white border-t border-gray-200 mt-12">
        <div className="container mx-auto px-4 py-6 text-center text-sm text-gray-600">
          <p className="mt-1 text-xs">Developed by Mohsin hassan & kashif khan</p>
        </div>
      </footer>
    </div>
  )
}
