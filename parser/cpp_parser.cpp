"""
Optional C++ crash log parser (Bonus component).

High-performance parser for processing large volumes of crash logs.
Uses Eigen library for efficient feature extraction.

To compile:
    g++ -std=c++17 -O3 -I/usr/include/eigen3 cpp_parser.cpp -o crash_parser

To use from Python:
    import subprocess
    result = subprocess.run(['./crash_parser', 'input.txt'], capture_output=True)
"""

#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <regex>
#include <optional>
#include <chrono>
#include <Eigen/Dense>

using namespace std;
using namespace Eigen;

// Defensive crash log parser in C++
class CrashLogParser {
public:
    struct ParsedLog {
        string raw_text;
        optional<string> error_type;
        optional<string> error_message;
        vector<string> stack_trace;
        string severity = "UNKNOWN";
        bool is_valid = true;
        vector<string> parse_errors;
        
        // Convert to feature vector
        VectorXd to_feature_vector() const {
            VectorXd features(5);
            features << 
                stack_trace.size(),
                error_message ? error_message->length() : 0,
                severity_to_value(severity),
                is_valid ? 1.0 : 0.0,
                parse_errors.size();
            return features;
        }
        
    private:
        static double severity_to_value(const string& sev) {
            if (sev == "FATAL") return 4.0;
            if (sev == "ERROR") return 3.0;
            if (sev == "WARNING") return 2.0;
            if (sev == "INFO") return 1.0;
            return 0.0;
        }
    };
    
    // Defensive parsing - never throws
    ParsedLog parse_single(const string& log_text) noexcept {
        ParsedLog result;
        result.raw_text = log_text;
        
        try {
            // Extract error type (defensive)
            result.error_type = extract_error_type(log_text);
            
            // Extract error message (defensive)
            result.error_message = extract_error_message(log_text);
            
            // Extract stack trace (defensive)
            result.stack_trace = extract_stack_trace(log_text);
            
            // Determine severity (always succeeds)
            result.severity = determine_severity(log_text);
            
        } catch (const exception& e) {
            result.parse_errors.push_back(string("Parse error: ") + e.what());
            result.is_valid = false;
        } catch (...) {
            result.parse_errors.push_back("Unknown parse error");
            result.is_valid = false;
        }
        
        return result;
    }
    
    // Parse multiple logs from file
    vector<ParsedLog> parse_file(const string& filename) noexcept {
        vector<ParsedLog> results;
        
        try {
            ifstream file(filename);
            if (!file.is_open()) {
                cerr << "Warning: Could not open file: " << filename << endl;
                return results;
            }
            
            string content((istreambuf_iterator<char>(file)),
                          istreambuf_iterator<char>());
            
            auto entries = split_entries(content);
            
            for (const auto& entry : entries) {
                if (!entry.empty()) {
                    results.push_back(parse_single(entry));
                }
            }
            
        } catch (const exception& e) {
            cerr << "Error reading file: " << e.what() << endl;
        }
        
        return results;
    }
    
    // Extract feature matrix for all logs
    MatrixXd extract_features(const vector<ParsedLog>& logs) const {
        if (logs.empty()) {
            return MatrixXd(0, 5);
        }
        
        MatrixXd features(logs.size(), 5);
        
        for (size_t i = 0; i < logs.size(); ++i) {
            features.row(i) = logs[i].to_feature_vector();
        }
        
        return features;
    }

private:
    optional<string> extract_error_type(const string& text) const {
        try {
            regex pattern(R"((\\w+Exception)|(\\w+Error))");
            smatch match;
            
            if (regex_search(text, match, pattern)) {
                return match[0].str();
            }
        } catch (...) {
            // Regex error - return nullopt
        }
        
        return nullopt;
    }
    
    optional<string> extract_error_message(const string& text) const {
        try {
            regex pattern(R"(Exception Message:\\s*(.+))");
            smatch match;
            
            if (regex_search(text, match, pattern)) {
                return match[1].str();
            }
        } catch (...) {
            // Regex error
        }
        
        return nullopt;
    }
    
    vector<string> extract_stack_trace(const string& text) const {
        vector<string> stack;
        
        try {
            istringstream stream(text);
            string line;
            bool in_stack = false;
            
            while (getline(stream, line)) {
                if (line.find("Stack trace:") != string::npos ||
                    line.find("  at ") != string::npos) {
                    in_stack = true;
                }
                
                if (in_stack && !line.empty()) {
                    stack.push_back(line);
                    if (stack.size() >= 50) break;  // Limit stack size
                }
            }
        } catch (...) {
            // Return partial stack trace
        }
        
        return stack;
    }
    
    string determine_severity(const string& text) const noexcept {
        string lower_text = text;
        transform(lower_text.begin(), lower_text.end(), 
                 lower_text.begin(), ::tolower);
        
        if (lower_text.find("fatal") != string::npos ||
            lower_text.find("crash") != string::npos ||
            lower_text.find("sigsegv") != string::npos) {
            return "FATAL";
        }
        
        if (lower_text.find("error") != string::npos ||
            lower_text.find("exception") != string::npos) {
            return "ERROR";
        }
        
        if (lower_text.find("warning") != string::npos) {
            return "WARNING";
        }
        
        if (lower_text.find("info") != string::npos) {
            return "INFO";
        }
        
        return "UNKNOWN";
    }
    
    vector<string> split_entries(const string& content) const {
        vector<string> entries;
        
        try {
            regex delimiter("---");
            sregex_token_iterator iter(content.begin(), content.end(), 
                                      delimiter, -1);
            sregex_token_iterator end;
            
            while (iter != end) {
                string entry = *iter++;
                if (!entry.empty()) {
                    entries.push_back(entry);
                }
            }
        } catch (...) {
            // Fall back to treating whole content as one entry
            entries.push_back(content);
        }
        
        return entries;
    }
};

// Main function demonstrating C++ parser
int main(int argc, char* argv[]) {
    cout << "=== C++ Crash Log Parser (Bonus) ===" << endl;
    
    if (argc < 2) {
        cerr << "Usage: " << argv[0] << " <crash_log_file>" << endl;
        return 1;
    }
    
    string filename = argv[1];
    
    CrashLogParser parser;
    
    auto start = chrono::high_resolution_clock::now();
    
    // Parse logs
    auto logs = parser.parse_file(filename);
    
    auto end = chrono::high_resolution_clock::now();
    auto duration = chrono::duration_cast<chrono::milliseconds>(end - start);
    
    cout << "\nParsed " << logs.size() << " log entries in " 
         << duration.count() << "ms" << endl;
    
    // Extract features
    auto features = parser.extract_features(logs);
    
    cout << "\nFeature matrix shape: " << features.rows() 
         << " x " << features.cols() << endl;
    
    // Display first few logs
    cout << "\nFirst 3 parsed logs:" << endl;
    for (size_t i = 0; i < min(size_t(3), logs.size()); ++i) {
        const auto& log = logs[i];
        cout << "\nLog #" << (i+1) << ":" << endl;
        cout << "  Error Type: " 
             << (log.error_type ? *log.error_type : "UNKNOWN") << endl;
        cout << "  Severity: " << log.severity << endl;
        cout << "  Stack Depth: " << log.stack_trace.size() << endl;
        cout << "  Valid: " << (log.is_valid ? "Yes" : "No") << endl;
    }
    
    cout << "\n=== Parsing Complete ===" << endl;
    cout << "Note: C++ parser demonstrates high-performance defensive parsing" << endl;
    
    return 0;
}
