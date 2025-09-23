import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Slider } from '../ui/slider';
import { companionAPI } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';

const OnboardingWizard = ({ onComplete }) => {
  const [questions, setQuestions] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const { user, updateUser } = useAuth();

  useEffect(() => {
    const loadQuestions = async () => {
      try {
        const response = await companionAPI.getOnboardingQuestions();
        setQuestions(response.data);
        setLoading(false);
      } catch (error) {
        console.error('Failed to load onboarding questions:', error);
        setLoading(false);
      }
    };

    loadQuestions();
  }, []);

  const handleAnswer = (questionId, value) => {
    setAnswers(prev => ({
      ...prev,
      [questionId]: value
    }));
  };

  const handleNext = () => {
    if (currentQuestion < questions.length - 1) {
      setCurrentQuestion(currentQuestion + 1);
    }
  };

  const handlePrevious = () => {
    if (currentQuestion > 0) {
      setCurrentQuestion(currentQuestion - 1);
    }
  };

  const handleSubmit = async () => {
    setSubmitting(true);
    try {
      // Format answers according to API expectations
      const formattedAnswers = questions.map(question => ({
        question_id: question.id,
        answer: answers[question.id] || null
      }));

      const submission = {
        user_id: user.id,
        answers: formattedAnswers
      };

      await companionAPI.submitOnboarding(submission);
      
      // Update user's onboarded status
      const updatedUser = { ...user, onboarded: true };
      updateUser(updatedUser);
      
      onComplete();
    } catch (error) {
      console.error('Failed to submit onboarding:', error);
      alert('Failed to submit onboarding. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const renderQuestion = (question) => {
    const currentAnswer = answers[question.id];

    switch (question.question_type) {
      case 'slider':
        return (
          <div className="space-y-4">
            <Label className="text-base">{question.question_text}</Label>
            <div className="px-4">
              <Slider
                value={currentAnswer ? [currentAnswer] : [question.min_value || 1]}
                onValueChange={(value) => handleAnswer(question.id, value[0])}
                max={question.max_value || 10}
                min={question.min_value || 1}
                step={1}
                className="w-full"
              />
              <div className="flex justify-between text-sm text-gray-500 mt-2">
                <span>{question.min_value || 1}</span>
                <span className="font-medium">
                  {currentAnswer || question.min_value || 1}
                </span>
                <span>{question.max_value || 10}</span>
              </div>
            </div>
          </div>
        );

      case 'radio':
        return (
          <div className="space-y-4">
            <Label className="text-base">{question.question_text}</Label>
            <div className="space-y-2">
              {question.options?.map((option) => (
                <label
                  key={option.value}
                  className="flex items-center space-x-3 p-3 border rounded-lg hover:bg-gray-50 cursor-pointer"
                >
                  <input
                    type="radio"
                    name={question.id}
                    value={option.value}
                    checked={currentAnswer === option.value}
                    onChange={(e) => handleAnswer(question.id, e.target.value)}
                    className="text-purple-600"
                  />
                  <span>{option.label}</span>
                </label>
              ))}
            </div>
          </div>
        );

      case 'tags':
        return (
          <div className="space-y-4">
            <Label className="text-base">{question.question_text}</Label>
            <div className="grid grid-cols-2 gap-2">
              {question.options?.map((option) => {
                const isSelected = Array.isArray(currentAnswer) 
                  ? currentAnswer.includes(option.value)
                  : currentAnswer === option.value;
                
                return (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => {
                      if (question.multiple) {
                        const current = Array.isArray(currentAnswer) ? currentAnswer : [];
                        const updated = isSelected
                          ? current.filter(v => v !== option.value)
                          : [...current, option.value];
                        handleAnswer(question.id, updated);
                      } else {
                        handleAnswer(question.id, option.value);
                      }
                    }}
                    className={`p-3 border rounded-lg text-sm transition-colors ${
                      isSelected
                        ? 'bg-purple-600 text-white border-purple-600'
                        : 'bg-white text-gray-700 border-gray-300 hover:bg-gray-50'
                    }`}
                  >
                    {option.label}
                  </button>
                );
              })}
            </div>
          </div>
        );

      case 'text':
        return (
          <div className="space-y-4">
            <Label className="text-base">{question.question_text}</Label>
            <Input
              value={currentAnswer || ''}
              onChange={(e) => handleAnswer(question.id, e.target.value)}
              placeholder="Your answer..."
            />
          </div>
        );

      default:
        return (
          <div className="space-y-4">
            <Label className="text-base">{question.question_text}</Label>
            <Input
              value={currentAnswer || ''}
              onChange={(e) => handleAnswer(question.id, e.target.value)}
              placeholder="Your answer..."
            />
          </div>
        );
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading onboarding questions...</p>
        </div>
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-50 flex items-center justify-center">
        <Card className="max-w-md">
          <CardContent className="text-center p-6">
            <p className="text-red-600">Failed to load onboarding questions.</p>
            <Button onClick={() => window.location.reload()} className="mt-4">
              Try Again
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const currentQ = questions[currentQuestion];
  const isLastQuestion = currentQuestion === questions.length - 1;
  const hasAnswer = answers[currentQ?.id] !== undefined && answers[currentQ?.id] !== '';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="min-h-screen bg-gradient-to-br from-purple-50 to-pink-50 p-4"
    >
      <div className="max-w-2xl mx-auto pt-8">
        <div className="mb-8">
          <div className="flex justify-between items-center mb-2">
            <h1 className="text-2xl font-bold">Companion Onboarding</h1>
            <span className="text-sm text-gray-600">
              {currentQuestion + 1} of {questions.length}
            </span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-purple-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${((currentQuestion + 1) / questions.length) * 100}%` }}
            />
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Question {currentQuestion + 1}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {currentQ && renderQuestion(currentQ)}

            <div className="flex justify-between pt-6">
              <Button
                variant="outline"
                onClick={handlePrevious}
                disabled={currentQuestion === 0}
              >
                Previous
              </Button>

              {isLastQuestion ? (
                <Button
                  onClick={handleSubmit}
                  disabled={!hasAnswer || submitting}
                  className="bg-green-600 hover:bg-green-700"
                >
                  {submitting ? 'Submitting...' : 'Complete Onboarding'}
                </Button>
              ) : (
                <Button
                  onClick={handleNext}
                  disabled={!hasAnswer}
                >
                  Next
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
};

export default OnboardingWizard;